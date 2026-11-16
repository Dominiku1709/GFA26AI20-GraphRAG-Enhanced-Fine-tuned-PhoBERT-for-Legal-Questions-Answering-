"""Admin feedback list and statistics: contract examples in mock mode, SQL on PostgreSQL in real mode (S3 3.3)."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID

from app.core.errors import MSG_VALIDATION, ApiError, ErrorCode
from app.repositories.stats import StatsRepository
from app.schemas.admin import AdminFeedbackPage, AdminStats, StatsLatency, StatsQuestions
from app.services.examples import ContractExamples
from app.services.pagination import decode_cursor, encode_cursor, invalid_cursor

DEFAULT_PERIOD_DAYS = 30


def resolve_period(date_from: date | None, date_to: date | None, today: date) -> tuple[date, date]:
    """Defaults: `to` = today, `from` = 30 days before `to` (contract `/admin/stats`)."""
    date_to = date_to or today
    date_from = date_from or date_to - timedelta(days=DEFAULT_PERIOD_DAYS)
    if date_from > date_to:
        raise ApiError(
            ErrorCode.VALIDATION_ERROR,
            MSG_VALIDATION,
            422,
            details={"fields": [{"loc": ["query", "from"], "msg": "'from' must not be after 'to'"}]},
        )
    return date_from, date_to


class MockStatsService:
    def __init__(self, examples: ContractExamples) -> None:
        self._examples = examples

    async def feedback_page(self, score: int | None, limit: int, cursor: str | None) -> AdminFeedbackPage:
        items = self._examples.get("admin_feedback_page")["items"]
        if score is not None:
            items = [item for item in items if item["score"] == score]
        offset = 0
        if cursor is not None:
            offset = decode_cursor(cursor).get("o")
            if not isinstance(offset, int) or offset < 0:
                raise invalid_cursor()
        page = items[offset : offset + limit]
        more = offset + limit < len(items)
        return AdminFeedbackPage.model_validate(
            {"items": page, "next_cursor": encode_cursor({"o": offset + limit}) if more else None}
        )

    async def stats(self, date_from: date | None, date_to: date | None, today: date) -> AdminStats:
        date_from, date_to = resolve_period(date_from, date_to, today)
        data = self._examples.get("admin_stats")
        data["period"] = {"from": date_from.isoformat(), "to": date_to.isoformat()}
        return AdminStats.model_validate(data)


def _round(value: Any, digits: int) -> float | None:
    return None if value is None else round(float(value), digits)


def _rate(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None  # denominator 0 => null (contract 8.10)


class StatsService:
    def __init__(self, repo: StatsRepository) -> None:
        self._repo = repo

    async def feedback_page(self, score: int | None, limit: int, cursor: str | None) -> AdminFeedbackPage:
        after = None
        if cursor is not None:
            payload = decode_cursor(cursor)
            try:
                after = (datetime.fromisoformat(payload["f"]), UUID(payload["i"]))
            except (KeyError, TypeError, ValueError) as exc:
                raise invalid_cursor() from exc
        rows = await self._repo.feedback(score, limit + 1, after)
        page, more = rows[:limit], len(rows) > limit
        last = page[-1] if more else None
        next_cursor = (
            encode_cursor({"f": last["feedback_at"].isoformat(), "i": str(last["message_id"])}) if last else None
        )
        return AdminFeedbackPage.model_validate({"items": page, "next_cursor": next_cursor})

    async def stats(self, date_from: date | None, date_to: date | None, today: date) -> AdminStats:
        date_from, date_to = resolve_period(date_from, date_to, today)
        start = datetime.combine(date_from, time(), UTC)
        end = datetime.combine(date_to + timedelta(days=1), time(), UTC)  # `to` is inclusive
        r, issues = await self._repo.summary(start, end)
        return AdminStats.model_validate(
            {
                "period": {"from": date_from, "to": date_to},
                "questions": {k: r[k] for k in StatsQuestions.model_fields},
                "generator": {"llm": r["llm"], "extractive": r["extractive"]},
                "feedback": {"up": r["up"], "down": r["down"]},
                "graph": {
                    "answers_with_graph_context": r["graph_context"],
                    "answers_citing_graph": r["graph_citing"],
                    "graph_context_rate": _rate(r["graph_context"], r["with_context"]),
                    "graph_citation_rate": _rate(r["graph_citing"], r["with_context"]),
                },
                "tokens": {
                    "prompt_avg": _round(r["prompt_avg"], 1),
                    "prompt_p95": _round(r["prompt_p95"], 1),
                    "completion_avg": _round(r["completion_avg"], 1),
                },
                "latency_ms": {k: _round(r[k], 1) for k in StatsLatency.model_fields},
                "llm_calls_avg": _round(r["llm_calls_avg"], 2),
                "check_issues": issues,
            }
        )

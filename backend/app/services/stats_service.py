"""Admin feedback list and statistics. S0 serves `contract/examples/`; SQL aggregation is S3 (task 3.3)."""

from datetime import date, timedelta

from app.core.errors import MSG_VALIDATION, ApiError, ErrorCode
from app.schemas.admin import AdminFeedbackPage, AdminStats
from app.services.examples import ContractExamples
from app.services.pagination import decode_cursor, encode_cursor, invalid_cursor

DEFAULT_PERIOD_DAYS = 30


class MockStatsService:
    def __init__(self, examples: ContractExamples) -> None:
        self._examples = examples

    def feedback_page(self, score: int | None, limit: int, cursor: str | None) -> AdminFeedbackPage:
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

    def stats(self, date_from: date | None, date_to: date | None, today: date) -> AdminStats:
        """Period defaults: `to` = today, `from` = 30 days before `to` (contract `/admin/stats`)."""
        date_to = date_to or today
        date_from = date_from or date_to - timedelta(days=DEFAULT_PERIOD_DAYS)
        if date_from > date_to:
            raise ApiError(
                ErrorCode.VALIDATION_ERROR,
                MSG_VALIDATION,
                422,
                details={"fields": [{"loc": ["query", "from"], "msg": "'from' must not be after 'to'"}]},
            )
        data = self._examples.get("admin_stats")
        data["period"] = {"from": date_from.isoformat(), "to": date_to.isoformat()}
        return AdminStats.model_validate(data)

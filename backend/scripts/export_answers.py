"""Export stored answers to one JSON file (PRD D32): backend snapshot, summary, and every answer as the API returns it.

Each result is the contract's `AssistantMessage` with `debug` filled in, plus `qid` (when known), `user`, `question`
and `config_version`. Conversations the user deleted are left out. Questions are stored PII-masked.

Usage (in backend/; needs postgres):
  uv run python scripts/export_answers.py --user-prefix e2e.r.so_sanh_40.
  uv run python scripts/export_answers.py --all --from 2026-11-18 --to 2026-11-19 --generator llm
"""

import argparse
import json
import statistics
import subprocess
import sys
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import API_VERSION, APP_VERSION, REPO_DIR, Settings, get_settings  # noqa: E402
from app.core.integrity import config_version, prompt_sha  # noqa: E402
from app.db.models import Conversation, Feedback, Message, User  # noqa: E402
from app.db.session import create_sync_engine  # noqa: E402
from app.repositories.records import FeedbackRecord, MessageRecord  # noqa: E402
from app.services.mappers import to_assistant_message  # noqa: E402

_RECORD_FIELDS = tuple(MessageRecord.__dataclass_fields__)
_FEEDBACK_FIELDS = tuple(FeedbackRecord.__dataclass_fields__)


def git_commit() -> dict[str, Any] | None:
    """Commit of this checkout; `dirty` = uncommitted changes. None without git."""

    def run(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=REPO_DIR, capture_output=True, text=True, check=True).stdout.strip()

    try:
        return {"commit": run("rev-parse", "--short", "HEAD"), "dirty": bool(run("status", "--porcelain"))}
    except (OSError, subprocess.CalledProcessError):
        return None


def backend_snapshot(settings: Settings) -> dict[str, Any]:
    """The configuration this checkout would answer with now; each answer carries its own `config_version`."""
    from app.engine.answer_gen import SYSTEM

    sha = prompt_sha(SYSTEM)
    version = config_version(settings.data_dir / "config" / "retrieval.json", sha, settings.llm_model_digest)
    return {
        "app_version": APP_VERSION,
        "api_version": API_VERSION,
        "qa_mode": settings.qa_mode,
        "llm": {"model": settings.llm_model, "digest": settings.llm_model_digest},
        "prompt_sha": sha,
        "config_version": version,
        "dense_encoder": settings.dense_model_name,
        "graph_backend": settings.graph_backend,
    }


def fetch(
    session: Session,
    *,
    start: date | None = None,
    end: date | None = None,
    user_prefix: str | None = None,
    generator: str | None = None,
    status: str | None = None,
    labels: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Answers in insertion order. `end` is inclusive (UTC dates); `labels` maps message id → qid."""
    question = aliased(Message)
    query = (
        select(Message, User.username, question.content, Feedback)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .join(User, User.id == Conversation.user_id)
        .outerjoin(question, question.id == Message.reply_to)
        .outerjoin(Feedback, Feedback.message_id == Message.id)
        .where(Message.role == "assistant", Conversation.deleted_at.is_(None))
        .order_by(Message.seq)
    )
    if start is not None:
        query = query.where(Message.created_at >= datetime.combine(start, time(), UTC))
    if end is not None:
        query = query.where(Message.created_at < datetime.combine(end + timedelta(days=1), time(), UTC))
    if user_prefix is not None:
        query = query.where(func.starts_with(User.username, user_prefix))
    if generator is not None:
        query = query.where(Message.generator == generator)
    if status is not None:
        query = query.where(Message.status == status)

    results = []
    for message, username, question_text, feedback in session.execute(query):
        record = MessageRecord(**{name: getattr(message, name) for name in _RECORD_FIELDS})
        fb = FeedbackRecord(**{name: getattr(feedback, name) for name in _FEEDBACK_FIELDS}) if feedback else None
        answer = to_assistant_message(record, fb, include_debug=True).model_dump(mode="json")
        results.append(
            {
                "qid": (labels or {}).get(str(message.id)),
                "user": username,
                "question": question_text,
                **answer,
                "config_version": message.config_version,
            }
        )
    return results


def _percentile(values: list[float], q: int) -> float | None:
    """Linear interpolation (same as PostgreSQL percentile_cont)."""
    if len(values) < 2:
        return values[0] if values else None
    return round(statistics.quantiles(values, n=100, method="inclusive")[q - 1], 1)


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Per generator (`chitchat` answers have none): outcome counts, seconds, tokens, thumbs, config versions."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        groups.setdefault(r["generator"] or "none", []).append(r)
    summary = {}
    for name, items in groups.items():
        seconds = [r["timings_ms"]["total"] / 1000 for r in items if r["timings_ms"]]
        usage = [r["usage"] for r in items if r["usage"]]
        thumbs = Counter(r["feedback"]["score"] for r in items if r["feedback"])
        summary[name] = {
            "count": len(items),
            "outcome": dict(Counter(r["status"] or r["state"] for r in items)),
            "cache_hits": sum(r["cache_hit"] for r in items),
            "seconds": {
                "p50": _percentile(seconds, 50),
                "p95": _percentile(seconds, 95),
                "mean": round(statistics.fmean(seconds), 1) if seconds else None,
            },
            "tokens": {
                "prompt": sum(u["prompt_tokens"] for u in usage),
                "completion": sum(u["completion_tokens"] for u in usage),
                "llm_calls": sum(u["llm_calls"] for u in usage),
            },
            "feedback": {"up": thumbs[1], "down": thumbs[-1]},
            "config_versions": sorted({r["config_version"] for r in items if r["config_version"]}),
        }
    return summary


def build_export(settings: Settings, results: list[dict[str, Any]], filters: dict[str, Any]) -> dict[str, Any]:
    backend = backend_snapshot(settings)
    seen = {r["config_version"] for r in results if r["config_version"]}
    return {
        "export": {
            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "filters": filters,
            "git": git_commit(),
            "count": len(results),
            "config_matches_current": seen <= {backend["config_version"]},
        },
        "backend": backend,
        "summary": summarise(results),
        "results": results,
    }


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def export(settings: Settings, out: Path, filters: dict[str, Any], labels: dict[str, str] | None = None) -> dict:
    """Query with `filters` (the keyword arguments of `fetch`), write `out`, return the export."""
    engine = create_sync_engine(settings)
    try:
        with Session(engine) as session:
            results = fetch(session, **filters, labels=labels)
    finally:
        engine.dispose()
    data = build_export(settings, results, {k: str(v) if isinstance(v, date) else v for k, v in filters.items()})
    write_json(out, data)
    return data


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # Windows consoles default to cp1252
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("--user-prefix", help="chỉ tài khoản có tên bắt đầu bằng chuỗi này (vd e2e.r.so_sanh_40.)")
    who.add_argument("--all", action="store_true", help="mọi tài khoản, kể cả người dùng thật (PRD 11.1, D32)")
    parser.add_argument("--from", dest="start", type=date.fromisoformat, help="ngày bắt đầu (UTC, YYYY-MM-DD)")
    parser.add_argument("--to", dest="end", type=date.fromisoformat, help="ngày kết thúc, tính cả ngày này (UTC)")
    parser.add_argument("--generator", choices=["llm", "extractive"])
    parser.add_argument("--status", choices=["answered", "fallback", "refused", "chitchat"])
    parser.add_argument("--out", type=Path, help="file JSON (mặc định runs/answers_<thời điểm>.json)")
    args = parser.parse_args()

    filters = {
        "start": args.start,
        "end": args.end,
        "user_prefix": args.user_prefix,
        "generator": args.generator,
        "status": args.status,
    }
    out = args.out or REPO_DIR / "runs" / f"answers_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    data = export(get_settings(), out, filters)
    print(f"{data['export']['count']} câu trả lời → {out}")
    print(json.dumps(data["summary"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

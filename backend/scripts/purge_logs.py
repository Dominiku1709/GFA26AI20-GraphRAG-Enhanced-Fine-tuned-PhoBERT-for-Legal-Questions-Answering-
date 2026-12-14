"""Hard-delete stored conversations (PRD 11.1, S3 3.4). Messages and feedback go with them (ON DELETE CASCADE).

* Always: conversations the user deleted (soft delete, `deleted_at` set).
* After `LOG_RETENTION_UNTIL` (default 2026-12-31): every conversation.
* Always: attachment text past `expires_at` that the API sweep has not deleted yet (PRD appendix E.8, D38);
  the files of deleted conversations go with them.
User accounts are never deleted here. Without `--yes` it only prints what would be deleted.

Usage (in backend/):
  uv run python scripts/purge_logs.py          # dry run: counts only
  uv run python scripts/purge_logs.py --yes    # delete
"""

import argparse
import sys
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import Connection, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.db.session import create_sync_engine  # noqa: E402

_COUNT = text("""
SELECT count(DISTINCT c.id), count(DISTINCT m.id), count(DISTINCT f.message_id)
FROM conversations c
LEFT JOIN messages m ON m.conversation_id = c.id
LEFT JOIN feedback f ON f.message_id = m.id
WHERE :everything OR c.deleted_at IS NOT NULL
""")
_DELETE = text("DELETE FROM conversations c WHERE :everything OR c.deleted_at IS NOT NULL")
_COUNT_FILES = text("""
SELECT count(*) FROM attachments a JOIN conversations c ON c.id = a.conversation_id
WHERE :everything OR c.deleted_at IS NOT NULL OR a.expires_at <= now()
""")
_DELETE_EXPIRED_FILES = text("DELETE FROM attachments WHERE expires_at <= now()")


def purge(
    connection: Connection, *, today: date, retention_until: date, execute: bool
) -> tuple[bool, int, int, int, int]:
    """(retention passed, conversations, messages, feedback, attachments) that are / would be deleted."""
    everything = today > retention_until
    conversations, messages, feedback = connection.execute(_COUNT, {"everything": everything}).one()
    attachments = connection.execute(_COUNT_FILES, {"everything": everything}).scalar_one()
    if execute:
        connection.execute(_DELETE_EXPIRED_FILES)
        connection.execute(_DELETE, {"everything": everything})  # CASCADE takes their attachments too
    return everything, conversations, messages, feedback, attachments


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # Windows consoles default to cp1252
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--yes", action="store_true", help="delete (default: dry run)")
    args = parser.parse_args()
    settings = get_settings()
    engine = create_sync_engine(settings)
    try:
        with engine.begin() as connection:
            everything, conversations, messages, feedback, attachments = purge(
                connection,
                today=datetime.now(UTC).date(),
                retention_until=settings.log_retention_until,
                execute=args.yes,
            )
    finally:
        engine.dispose()
    scope = (
        f"đã quá hạn lưu {settings.log_retention_until}: toàn bộ hội thoại"
        if everything
        else f"chưa tới hạn lưu {settings.log_retention_until}: chỉ hội thoại người dùng đã xoá"
    )
    verb = "Đã xoá" if args.yes else "Sẽ xoá (chạy thử, thêm --yes để xoá thật)"
    print(
        f"{verb} — {scope}: {conversations} hội thoại, {messages} tin nhắn, {feedback} phản hồi, "
        f"{attachments} tệp đính kèm (gồm tệp đã hết hạn)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

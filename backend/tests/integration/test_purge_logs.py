"""`scripts/purge_logs.py` on the real database, inside a transaction that is rolled back."""

from collections.abc import Iterator
from datetime import date
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, text

from app.core.config import get_settings
from app.db.session import create_sync_engine
from scripts.purge_logs import purge

pytestmark = pytest.mark.integration

RETENTION = date(2026, 12, 31)


@pytest.fixture
def connection() -> Iterator[Connection]:
    engine = create_sync_engine(get_settings())
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            yield conn
        finally:
            transaction.rollback()
    engine.dispose()


def conversation(conn: Connection, user_id: UUID, *, deleted: bool) -> UUID:
    cid = conn.execute(
        text("INSERT INTO conversations (user_id, title, deleted_at) VALUES (:u, 't', :d) RETURNING id"),
        {"u": user_id, "d": "2026-11-01T00:00:00Z" if deleted else None},
    ).scalar_one()
    mid = uuid4()
    conn.execute(
        text("INSERT INTO messages (id, conversation_id, role, state) VALUES (:m, :c, 'assistant', 'completed')"),
        {"m": mid, "c": cid},
    )
    conn.execute(text("INSERT INTO feedback (message_id, score) VALUES (:m, 1)"), {"m": mid})
    return cid


def exists(conn: Connection, cid: UUID) -> bool:
    return conn.execute(text("SELECT count(*) FROM conversations WHERE id = :c"), {"c": cid}).scalar_one() == 1


def test_purge(connection: Connection) -> None:
    user_id = connection.execute(
        text("INSERT INTO users (username, password_hash) VALUES (:n, 'h') RETURNING id"),
        {"n": f"purge.{uuid4().hex[:8]}"},
    ).scalar_one()
    kept, deleted = conversation(connection, user_id, deleted=False), conversation(connection, user_id, deleted=True)
    insert_file = text(
        "INSERT INTO attachments (conversation_id, user_id, idx, filename, media_type, size_bytes, status, sha256, "
        "expires_at) VALUES (:c, :u, :i, 'a.png', 'image/png', 1, 'ready', 'x', now() + make_interval(hours => :h)) "
        "RETURNING id"
    )
    expired_file = connection.execute(insert_file, {"c": kept, "u": user_id, "i": 1, "h": -1}).scalar_one()
    live_file = connection.execute(insert_file, {"c": kept, "u": user_id, "i": 2, "h": 1}).scalar_one()

    dry = purge(connection, today=date(2026, 11, 16), retention_until=RETENTION, execute=False)
    assert dry[0] is False and dry[1:] >= (1, 1, 1)
    assert exists(connection, deleted)  # dry run deletes nothing

    purge(connection, today=date(2026, 11, 16), retention_until=RETENTION, execute=True)
    assert not exists(connection, deleted) and exists(connection, kept)
    files = connection.execute(text("SELECT id FROM attachments WHERE conversation_id = :c"), {"c": kept}).scalars()
    assert set(files) == {live_file} and expired_file != live_file  # expired text goes even in a kept conversation
    orphans = "SELECT count(*) FROM feedback f LEFT JOIN messages m ON m.id = f.message_id WHERE m.id IS NULL"
    assert connection.execute(text(orphans)).scalar_one() == 0

    assert purge(connection, today=date(2027, 1, 1), retention_until=RETENTION, execute=True)[0] is True
    assert not exists(connection, kept)
    assert connection.execute(text("SELECT count(*) FROM users WHERE id = :u"), {"u": user_id}).scalar_one() == 1

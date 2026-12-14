"""Real PostgreSQL + pgvector, Neo4j and Redis from docker compose (PRD 12.1). Run: pytest -m integration.

Needs `docker compose up -d postgres neo4j redis` and `alembic upgrade head`. Every DB test rolls back.
"""

import math
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from neo4j import GraphDatabase
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.config import get_settings
from app.db.models import EMBEDDING_DIM
from app.db.session import create_engine

pytestmark = pytest.mark.integration

# Exact search query of PRD 9.1 (inner product on L2-normalized vectors). Ties: higher ordinal first, as FAISS
# IndexFlatIP does (see app/repositories/vector_store.py).
SEARCH_SQL = text(
    "SELECT id, -(embedding <#> CAST(:q AS vector)) AS score FROM passages "
    "ORDER BY embedding <#> CAST(:q AS vector), ordinal DESC LIMIT :k"
)


def unit_vector(*weights: float) -> str:
    values = list(weights) + [0.0] * (EMBEDDING_DIM - len(weights))
    norm = math.sqrt(sum(v * v for v in values))
    return "[" + ",".join(str(v / norm) for v in values) + "]"


@pytest.fixture
async def conn() -> AsyncIterator[AsyncConnection]:
    engine = create_engine(get_settings())
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                yield connection
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


async def test_schema_is_migrated(conn: AsyncConnection) -> None:
    version = (await conn.execute(text("SELECT version_num FROM alembic_version"))).scalar_one()
    assert version == "0006"
    assert (await conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))).scalar_one()
    tables = set((await conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))).scalars())
    assert {"users", "conversations", "messages", "feedback", "passages", "attachments", "attachment_chunks"} <= tables


async def test_no_ann_index_on_passages(conn: AsyncConnection) -> None:
    methods = (
        await conn.execute(
            text(
                "SELECT am.amname FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid "
                "JOIN pg_am am ON am.oid = c.relam WHERE i.indrelid = 'passages'::regclass"
            )
        )
    ).scalars()
    assert set(methods) == {"btree"}  # PRD D2: exact search, no HNSW / IVFFlat


async def test_exact_vector_search_order(conn: AsyncConnection) -> None:
    await conn.execute(text("DELETE FROM passages"))  # real vectors may be loaded; the fixture rolls this back
    rows = [
        ("A.D1", 0, unit_vector(1, 0)),
        ("B.D1", 1, unit_vector(0.6, 0.8)),
        ("C.D1", 2, unit_vector(1, 0)),  # same vector as A: tie, higher ordinal first
        ("D.D1", 3, unit_vector(0, 1)),
    ]
    for passage_id, ordinal, vector in rows:
        await conn.execute(
            text(
                "INSERT INTO passages (id, ordinal, doc_id, status, embedding) "
                "VALUES (:id, :ordinal, :doc, 'con_hieu_luc', CAST(:v AS vector))"
            ),
            {"id": passage_id, "ordinal": ordinal, "doc": passage_id.split(".")[0], "v": vector},
        )
    result = (await conn.execute(SEARCH_SQL, {"q": unit_vector(1, 0), "k": 3})).all()
    assert [r.id for r in result] == ["C.D1", "A.D1", "B.D1"]
    assert result[0].score == pytest.approx(1.0, abs=1e-6)
    assert result[2].score == pytest.approx(0.6, abs=1e-6)


async def test_constraints_and_cascade(conn: AsyncConnection) -> None:
    user = (
        await conn.execute(
            text("INSERT INTO users (username, password_hash) VALUES (:u, 'x') RETURNING id"), {"u": f"u{uuid4().hex}"}
        )
    ).scalar_one()
    conversation = (
        await conn.execute(text("INSERT INTO conversations (user_id) VALUES (:u) RETURNING id"), {"u": user})
    ).scalar_one()
    question = (
        await conn.execute(
            text("INSERT INTO messages (conversation_id, role, content) VALUES (:c, 'user', 'Hỏi?') RETURNING id"),
            {"c": conversation},
        )
    ).scalar_one()
    answer = (
        await conn.execute(
            text(
                "INSERT INTO messages (conversation_id, role, reply_to, state) "
                "VALUES (:c, 'assistant', :q, 'pending') RETURNING id"
            ),
            {"c": conversation, "q": question},
        )
    ).scalar_one()
    defaults = (
        await conn.execute(
            text(
                "SELECT citations, system_warnings, effective_note, cache_hit, attachment_ids, doc_check "
                "FROM messages WHERE id = :id"
            ),
            {"id": answer},
        )
    ).one()
    assert tuple(defaults) == ([], [], "", False, [], None)
    await conn.execute(text("UPDATE messages SET mode = 'doc_check' WHERE id = :m"), {"m": answer})  # v2.3.0
    attachment = (
        await conn.execute(
            text(
                "INSERT INTO attachments (conversation_id, user_id, idx, filename, media_type, size_bytes, status, "
                "sha256, expires_at) VALUES (:c, :u, 1, 'a.png', 'image/png', 10, 'ready', 'x', now()) RETURNING id"
            ),
            {"c": conversation, "u": user},
        )
    ).scalar_one()
    await conn.execute(
        text(
            "INSERT INTO attachment_chunks (attachment_id, chunk_id, page, ord, text) "
            "VALUES (:a, 'F1.P1.C1', 1, 1, 'x')"
        ),
        {"a": attachment},
    )
    await conn.execute(text("INSERT INTO feedback (message_id, score) VALUES (:m, 1)"), {"m": answer})

    for bad_sql in (
        "INSERT INTO feedback (message_id, score) VALUES (:m, 0)",
        "UPDATE messages SET state = 'done' WHERE id = :m",
        "UPDATE messages SET role = 'system' WHERE id = :m",
        "UPDATE messages SET mode = 'other' WHERE id = :m",
        "UPDATE attachments SET status = 'done' WHERE id = :a",
    ):
        savepoint = await conn.begin_nested()
        with pytest.raises(IntegrityError):
            await conn.execute(text(bad_sql), {"m": answer, "a": attachment})
        await savepoint.rollback()

    await conn.execute(text("DELETE FROM users WHERE id = :u"), {"u": user})  # cascades to the conversation
    remaining = await conn.execute(
        text("SELECT count(*) FROM messages WHERE conversation_id = :c"), {"c": conversation}
    )
    assert remaining.scalar_one() == 0
    assert (
        await conn.execute(text("SELECT count(*) FROM feedback WHERE message_id = :m"), {"m": answer})
    ).scalar_one() == 0
    for sql in (
        "SELECT count(*) FROM attachments WHERE id = :a",
        "SELECT count(*) FROM attachment_chunks WHERE attachment_id = :a",
    ):
        assert (await conn.execute(text(sql), {"a": attachment})).scalar_one() == 0


def test_neo4j_reachable() -> None:
    settings = get_settings()
    auth = (settings.neo4j_user, settings.neo4j_password.get_secret_value())
    with GraphDatabase.driver(settings.neo4j_uri, auth=auth) as driver:
        driver.verify_connectivity()
        records, _, _ = driver.execute_query("RETURN 1 AS one", database_=settings.neo4j_database)
        assert records[0]["one"] == 1


async def test_redis_reachable() -> None:
    redis = Redis.from_url(get_settings().redis_url)
    try:
        key = f"test:{uuid4()}"
        assert await redis.ping()
        await redis.set(key, "1", ex=5)
        assert await redis.get(key) == b"1"
        assert 0 < await redis.ttl(key) <= 5
        await redis.delete(key)
    finally:
        await redis.aclose()

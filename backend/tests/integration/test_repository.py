"""PostgresRepository against the real database (PRD 12.1). Every test runs inside one transaction that is rolled
back; the repository's own commits become savepoints."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import get_settings
from app.db.session import create_engine
from app.repositories.postgres import PostgresRepository
from app.repositories.records import MessageRecord

pytestmark = pytest.mark.integration

T0 = datetime(2026, 11, 13, 9, 0, tzinfo=UTC)


@pytest.fixture
async def repo() -> AsyncIterator[PostgresRepository]:
    engine = create_engine(get_settings())
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                sessions = async_sessionmaker(
                    bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
                )
                yield PostgresRepository(sessions)
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


async def test_users(repo: PostgresRepository) -> None:
    user = await repo.create_user("repo.test", "hash", T0)
    assert user is not None
    assert await repo.create_user("repo.test", "other", T0) is None
    assert (await repo.get_user(user.id)) == user
    assert (await repo.get_user_by_username("repo.test")) == user
    assert await repo.get_user(uuid4()) is None


async def test_conversations_are_scoped_and_paged(repo: PostgresRepository) -> None:
    alice = await repo.create_user("alice.repo", "h", T0)
    bob = await repo.create_user("bob.repo", "h", T0)
    assert alice and bob
    created = [await repo.create_conversation(alice.id, f"c{i}", T0 + timedelta(minutes=i)) for i in range(3)]
    assert await repo.get_conversation(bob.id, created[0].id) is None

    first = await repo.list_conversations(alice.id, 2, None)
    assert [c.title for c in first] == ["c2", "c1"]
    rest = await repo.list_conversations(alice.id, 2, (first[-1].updated_at, first[-1].id))
    assert [c.title for c in rest] == ["c0"]

    created[0].deleted_at = T0 + timedelta(hours=1)
    created[0].title = "renamed"
    await repo.save_conversation(created[0])
    assert await repo.get_conversation(alice.id, created[0].id) is None
    assert [c.title for c in await repo.list_conversations(alice.id, 10, None)] == ["c2", "c1"]


async def test_messages_lifecycle_and_feedback(repo: PostgresRepository) -> None:
    user = await repo.create_user("msg.repo", "h", T0)
    assert user
    conversation = await repo.create_conversation(user.id, None, T0)
    question = await repo.add_message(
        MessageRecord(id=uuid4(), conversation_id=conversation.id, role="user", content="hỏi", created_at=T0)
    )
    # same created_at as the question: seq keeps them in order
    answer = await repo.add_message(
        MessageRecord(
            id=uuid4(),
            conversation_id=conversation.id,
            role="assistant",
            content=None,
            created_at=T0,
            reply_to=question.id,
            state="pending",
        )
    )
    assert answer.seq > question.seq
    assert [m.id for m in await repo.list_messages(conversation.id, 10, None)] == [answer.id, question.id]
    assert [m.id for m in await repo.list_messages(conversation.id, 10, answer.seq)] == [question.id]

    answer.state, answer.status, answer.generator, answer.content = "completed", "answered", "llm", "Đáp [L91_2025.D1]"
    answer.citations = [{"id": "L91_2025.D1"}]
    answer.analysis = {"as_of": "2026-11-13"}
    answer.ms_total, answer.config_version, answer.mode = 1234.5, "b4c24a0975c8", "lookup"
    answer.completed_at = T0 + timedelta(seconds=5)
    await repo.save_message(answer)
    stored = await repo.get_message(answer.id)
    assert stored == answer
    assert await repo.message_stats(conversation.id) == (2, answer.completed_at)
    assert (await repo.recent_totals_ms(20))[0] == 1234.5
    assert 1234.5 not in await repo.recent_totals_ms(20, "case_analysis")  # ETA history per mode (D28)

    feedback = await repo.upsert_feedback(answer.id, 1, "tốt", T0)
    assert (feedback.score, feedback.note) == (1, "tốt")
    later = T0 + timedelta(minutes=1)
    feedback = await repo.upsert_feedback(answer.id, -1, None, later)
    assert (feedback.score, feedback.note, feedback.created_at, feedback.updated_at) == (-1, None, T0, later)
    await repo.delete_feedback(answer.id)
    await repo.delete_feedback(answer.id)
    assert await repo.get_feedback(answer.id) is None


async def test_fail_pending(repo: PostgresRepository) -> None:
    user = await repo.create_user("pending.repo", "h", T0)
    assert user
    conversation = await repo.create_conversation(user.id, None, T0)
    question = await repo.add_message(
        MessageRecord(id=uuid4(), conversation_id=conversation.id, role="user", content="q", created_at=T0)
    )
    pending = await repo.add_message(
        MessageRecord(
            id=uuid4(),
            conversation_id=conversation.id,
            role="assistant",
            content=None,
            created_at=T0,
            reply_to=question.id,
            state="pending",
        )
    )
    error = {"code": "INTERNAL", "message": "x"}
    assert await repo.fail_pending(error) >= 1
    stored = await repo.get_message(pending.id)
    assert stored and (stored.state, stored.error) == ("failed", error)

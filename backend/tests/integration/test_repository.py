"""PostgresRepository against the real database (PRD 12.1). Every test runs inside one transaction that is rolled
back; the repository's own commits become savepoints."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import get_settings
from app.db.session import create_engine
from app.repositories.postgres import PostgresRepository
from app.repositories.records import AttachmentRecord, ChunkRecord, MessageRecord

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


def _file(conversation_id: UUID, user_id: UUID) -> AttachmentRecord:
    return AttachmentRecord(
        uuid4(), conversation_id, user_id, 0, "a.png", "image/png", 10, "sha", T0, T0 + timedelta(1)
    )


async def test_attachments(repo: PostgresRepository) -> None:
    """PRD appendix E.8: per-conversation index and limit, owner only, chunks, edit, expiry, cascade."""
    alice = await repo.create_user("alice.files", "h", T0)
    bob = await repo.create_user("bob.files", "h", T0)
    assert alice and bob
    conversation = await repo.create_conversation(alice.id, None, T0)
    first = await repo.add_attachment(_file(conversation.id, alice.id), 2)
    second = await repo.add_attachment(_file(conversation.id, alice.id), 2)
    assert first and second and (first.idx, second.idx) == (1, 2)
    assert await repo.add_attachment(_file(conversation.id, alice.id), 2) is None  # per-conversation limit
    assert await repo.get_attachment(bob.id, first.id) is None

    first.status, first.pages, first.confidence = "ready", 1, 0.9
    first.warnings = [{"code": "LOW_CONFIDENCE", "page": 1, "message": "m"}]
    chunks = [ChunkRecord("F1.P1.C2", 1, 2, "hai"), ChunkRecord("F1.P1.C1", 1, 1, "một", 0.8, [0, 0, 5, 5])]
    assert await repo.finish_attachment(first, chunks)
    stored = await repo.get_attachment(alice.id, first.id)
    assert stored is not None and (stored.status, stored.warnings) == ("ready", first.warnings)
    assert [c.chunk_id for c in await repo.list_chunks(first.id)] == ["F1.P1.C1", "F1.P1.C2"]
    assert await repo.update_chunk(first.id, "F1.P1.C2", "sửa")
    assert not await repo.update_chunk(first.id, "F1.P9.C1", "x")
    edited = (await repo.list_chunks(first.id))[1]
    assert (edited.text, edited.edited) == ("sửa", True)

    assert await repo.fail_processing_attachments({"code": "ATTACHMENT_FAILED", "message": "m"}) >= 1
    assert (await repo.get_attachment(alice.id, second.id)).status == "failed"  # type: ignore[union-attr]
    await repo.delete_attachment(second.id)
    assert not await repo.finish_attachment(second, [])  # deleted while it was being read

    assert [a.id for a in await repo.list_attachments(conversation.id, T0)] == [first.id]
    assert await repo.list_attachments(conversation.id, T0 + timedelta(days=2)) == []
    assert await repo.delete_expired_attachments(T0 + timedelta(days=2)) >= 1
    assert await repo.get_attachment(alice.id, first.id) is None
    assert await repo.list_chunks(first.id) == []

    third = await repo.add_attachment(_file(conversation.id, alice.id), 2)
    assert third is not None
    await repo.delete_conversation_attachments(conversation.id)
    assert await repo.get_attachment(alice.id, third.id) is None


async def test_message_attachment_fields(repo: PostgresRepository) -> None:
    user = await repo.create_user("files.msg", "h", T0)
    assert user
    conversation = await repo.create_conversation(user.id, None, T0)
    ids = [uuid4()]
    answer = MessageRecord(
        id=uuid4(),
        conversation_id=conversation.id,
        role="assistant",
        content=None,
        created_at=T0,
        state="pending",
        mode="doc_check",
        attachment_ids=ids,
        doc_check={"references": [], "numbers": [], "summary": {}},
    )
    await repo.add_message(answer)
    stored = await repo.get_message(answer.id)
    assert stored and (stored.mode, stored.attachment_ids, stored.doc_check) == ("doc_check", ids, answer.doc_check)

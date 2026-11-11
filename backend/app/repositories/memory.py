"""In-memory storage used by `QA_MODE=mock` (PRD 10.1). Records mirror the PostgreSQL tables of PRD 9.1."""

import itertools
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID, uuid4


@dataclass
class UserRecord:
    id: UUID
    username: str  # trimmed + lowercased
    password_hash: str
    created_at: datetime


@dataclass
class ConversationRecord:
    id: UUID
    user_id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None


@dataclass
class MessageRecord:
    id: UUID
    conversation_id: UUID
    role: Literal["user", "assistant"]
    content: str | None
    created_at: datetime
    reply_to: UUID | None = None
    # assistant only
    state: str | None = None
    status: str | None = None
    generator: str | None = None
    citations: list[dict[str, Any]] = field(default_factory=list)
    check_result: dict[str, Any] | None = None
    context: list[dict[str, Any]] | None = None
    analysis: dict[str, Any] | None = None
    first_draft: dict[str, Any] | None = None
    system_warnings: list[dict[str, Any]] = field(default_factory=list)
    effective_note: str = ""
    partial_refusal: bool = False
    as_of: date | None = None
    error: dict[str, Any] | None = None
    tries: int | None = None
    fallback: bool | None = None
    cache_hit: bool = False
    usage_model: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    llm_calls: int | None = None
    ms_queue_wait: float | None = None
    ms_retrieval: float | None = None
    ms_total: float | None = None
    completed_at: datetime | None = None
    seq: int = 0  # insertion order, breaks created_at ties


@dataclass
class FeedbackRecord:
    message_id: UUID
    score: int
    note: str | None
    created_at: datetime
    updated_at: datetime


class InMemoryRepository:
    """Users, conversations, messages and feedback kept in process memory (lost on restart)."""

    def __init__(self) -> None:
        self._users: dict[UUID, UserRecord] = {}
        self._conversations: dict[UUID, ConversationRecord] = {}
        self._messages: dict[UUID, MessageRecord] = {}
        self._conversation_messages: dict[UUID, list[UUID]] = {}
        self._feedback: dict[UUID, FeedbackRecord] = {}
        self._seq = itertools.count(1)

    # ------------------------------------------------------------------ users
    async def create_user(self, username: str, password_hash: str, now: datetime) -> UserRecord | None:
        """None when the (already normalized) username is taken."""
        if await self.get_user_by_username(username) is not None:
            return None
        record = UserRecord(id=uuid4(), username=username, password_hash=password_hash, created_at=now)
        self._users[record.id] = record
        return record

    async def get_user(self, user_id: UUID) -> UserRecord | None:
        return self._users.get(user_id)

    async def get_user_by_username(self, username: str) -> UserRecord | None:
        return next((u for u in self._users.values() if u.username == username), None)

    # ------------------------------------------------------------------ conversations
    async def create_conversation(self, user_id: UUID, title: str | None, now: datetime) -> ConversationRecord:
        record = ConversationRecord(id=uuid4(), user_id=user_id, title=title, created_at=now, updated_at=now)
        self._conversations[record.id] = record
        self._conversation_messages[record.id] = []
        return record

    async def get_conversation(self, user_id: UUID, conversation_id: UUID) -> ConversationRecord | None:
        record = self._conversations.get(conversation_id)
        if record is None or record.user_id != user_id or record.deleted_at is not None:
            return None
        return record

    async def list_conversations(
        self, user_id: UUID, limit: int, after: tuple[datetime, UUID] | None
    ) -> list[ConversationRecord]:
        """Most recently updated first; `after` is the (updated_at, id) of the last item of the previous page."""
        records = sorted(
            (r for r in self._conversations.values() if r.user_id == user_id and r.deleted_at is None),
            key=lambda r: (r.updated_at, str(r.id)),
            reverse=True,
        )
        if after is not None:
            records = [r for r in records if (r.updated_at, str(r.id)) < (after[0], str(after[1]))]
        return records[:limit]

    async def save_conversation(self, record: ConversationRecord) -> None:
        self._conversations[record.id] = record

    async def message_stats(self, conversation_id: UUID) -> tuple[int, datetime | None]:
        """(message count, time of the latest message activity)."""
        messages = [self._messages[mid] for mid in self._conversation_messages.get(conversation_id, [])]
        times = [m.completed_at or m.created_at for m in messages]
        return len(messages), max(times, default=None)

    # ------------------------------------------------------------------ messages
    async def add_message(self, record: MessageRecord) -> MessageRecord:
        record.seq = next(self._seq)
        self._messages[record.id] = record
        self._conversation_messages[record.conversation_id].append(record.id)
        return record

    async def save_message(self, record: MessageRecord) -> None:
        self._messages[record.id] = record

    async def get_message(self, message_id: UUID) -> MessageRecord | None:
        return self._messages.get(message_id)

    async def list_messages(self, conversation_id: UUID, limit: int, before_seq: int | None) -> list[MessageRecord]:
        """Newest first, at most `limit`, only messages older than `before_seq` when given."""
        records = [self._messages[mid] for mid in reversed(self._conversation_messages.get(conversation_id, []))]
        if before_seq is not None:
            records = [r for r in records if r.seq < before_seq]
        return records[:limit]

    async def recent_totals_ms(self, n: int) -> list[float]:
        """`ms_total` of the latest `n` completed, non-cached answers (for `eta_seconds`, contract 8.9)."""
        done = [
            m
            for m in self._messages.values()
            if m.role == "assistant" and m.state == "completed" and not m.cache_hit and m.ms_total is not None
        ]
        done.sort(key=lambda m: m.seq, reverse=True)
        return [m.ms_total for m in done[:n] if m.ms_total is not None]

    # ------------------------------------------------------------------ feedback
    async def get_feedback(self, message_id: UUID) -> FeedbackRecord | None:
        return self._feedback.get(message_id)

    async def upsert_feedback(self, message_id: UUID, score: int, note: str | None, now: datetime) -> FeedbackRecord:
        existing = self._feedback.get(message_id)
        created_at = existing.created_at if existing else now
        record = FeedbackRecord(message_id=message_id, score=score, note=note, created_at=created_at, updated_at=now)
        self._feedback[message_id] = record
        return record

    async def delete_feedback(self, message_id: UUID) -> None:
        self._feedback.pop(message_id, None)

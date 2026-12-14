"""In-memory storage used by `QA_MODE=mock` (PRD 10.1). Records mirror the PostgreSQL tables of PRD 9.1."""

import itertools
from dataclasses import replace
from datetime import datetime
from uuid import UUID, uuid4

from app.repositories.records import (
    AttachmentRecord,
    ChunkRecord,
    ConversationRecord,
    FeedbackRecord,
    MessageRecord,
    UserRecord,
)


class InMemoryRepository:
    """Users, conversations, messages and feedback kept in process memory (lost on restart)."""

    def __init__(self) -> None:
        self._users: dict[UUID, UserRecord] = {}
        self._conversations: dict[UUID, ConversationRecord] = {}
        self._messages: dict[UUID, MessageRecord] = {}
        self._conversation_messages: dict[UUID, list[UUID]] = {}
        self._feedback: dict[UUID, FeedbackRecord] = {}
        self._attachments: dict[UUID, AttachmentRecord] = {}
        self._chunks: dict[UUID, list[ChunkRecord]] = {}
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

    async def recent_totals_ms(self, n: int, mode: str = "lookup") -> list[float]:
        """`ms_total` of the latest `n` completed, non-cached, non-small-talk answers (`eta_seconds`, contract 8.9)."""
        done = [
            m
            for m in self._messages.values()
            if m.role == "assistant"
            and m.state == "completed"
            and not m.cache_hit
            and m.status != "chitchat"
            and m.ms_total is not None
            and m.mode == mode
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

    # ------------------------------------------------------------------ attachments (PRD appendix E.8)
    async def add_attachment(self, record: AttachmentRecord, max_per_conversation: int) -> AttachmentRecord | None:
        """Sets `idx` (next "Tệp n" of the conversation). None when the conversation already has
        `max_per_conversation` unexpired files."""
        same = [a for a in self._attachments.values() if a.conversation_id == record.conversation_id]
        if sum(a.expires_at > record.created_at for a in same) >= max_per_conversation:
            return None
        record.idx = max((a.idx for a in same), default=0) + 1
        self._attachments[record.id] = replace(record)
        self._chunks[record.id] = []
        return record

    async def get_attachment(self, user_id: UUID, attachment_id: UUID) -> AttachmentRecord | None:
        """Only the owner's file, and only while its conversation is not deleted."""
        record = self._attachments.get(attachment_id)
        if record is None or record.user_id != user_id:
            return None
        if await self.get_conversation(user_id, record.conversation_id) is None:
            return None
        return replace(record)

    async def list_attachments(self, conversation_id: UUID, now: datetime) -> list[AttachmentRecord]:
        records = [a for a in self._attachments.values() if a.conversation_id == conversation_id and a.expires_at > now]
        return [replace(a) for a in sorted(records, key=lambda a: a.idx)]

    async def finish_attachment(self, record: AttachmentRecord, chunks: list[ChunkRecord]) -> bool:
        """Store the result of reading; False when the file was deleted meanwhile."""
        if record.id not in self._attachments:
            return False
        self._attachments[record.id] = replace(record)
        self._chunks[record.id] = [replace(c) for c in chunks]
        return True

    async def list_chunks(self, attachment_id: UUID) -> list[ChunkRecord]:
        return sorted((replace(c) for c in self._chunks.get(attachment_id, [])), key=lambda c: (c.page, c.ord))

    async def update_chunk(self, attachment_id: UUID, chunk_id: str, text: str) -> bool:
        chunk = next((c for c in self._chunks.get(attachment_id, []) if c.chunk_id == chunk_id), None)
        if chunk is None:
            return False
        chunk.text, chunk.edited = text, True
        return True

    async def delete_attachment(self, attachment_id: UUID) -> None:
        self._attachments.pop(attachment_id, None)
        self._chunks.pop(attachment_id, None)

    async def delete_conversation_attachments(self, conversation_id: UUID) -> None:
        for record in [a for a in self._attachments.values() if a.conversation_id == conversation_id]:
            await self.delete_attachment(record.id)

    async def delete_expired_attachments(self, now: datetime) -> int:
        expired = [a.id for a in self._attachments.values() if a.expires_at <= now]
        for attachment_id in expired:
            await self.delete_attachment(attachment_id)
        return len(expired)

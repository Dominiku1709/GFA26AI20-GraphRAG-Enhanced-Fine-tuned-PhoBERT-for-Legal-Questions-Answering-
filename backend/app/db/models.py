"""PostgreSQL tables (PRD 9.1). No IP, user agent, name or email is ever stored; users have only a username."""

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    REAL,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    SmallInteger,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

EMBEDDING_DIM = 768
_UUID_DEFAULT = text("gen_random_uuid()")
_EMPTY_JSON_ARRAY = text("'[]'::jsonb")


def _created_at() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, server_default=_UUID_DEFAULT)
    username: Mapped[str] = mapped_column(Text, nullable=False, unique=True)  # trimmed + lowercased
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)  # argon2
    created_at: Mapped[datetime] = _created_at()


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, server_default=_UUID_DEFAULT)
    user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str | None] = mapped_column(Text)  # first 60 chars of the first question, PII masked
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # soft delete


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="role"),
        CheckConstraint("state IN ('pending', 'completed', 'failed')", name="state"),
        CheckConstraint("status IN ('answered', 'fallback', 'refused', 'chitchat')", name="status"),
        CheckConstraint("generator IN ('llm', 'extractive')", name="generator"),
        CheckConstraint("mode IN ('lookup', 'case_analysis', 'doc_check')", name="mode"),
    )

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, server_default=_UUID_DEFAULT)
    # Insertion order: user question and its answer can share a created_at; history pages by seq (migration 0003).
    seq: Mapped[int] = mapped_column(BigInteger, Identity(always=True), nullable=False, unique=True)
    conversation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str | None] = mapped_column(Text)  # PII masked; NULL until the assistant answer is completed
    reply_to: Mapped[UUID | None] = mapped_column(PgUUID(as_uuid=True), ForeignKey("messages.id", ondelete="SET NULL"))
    # assistant only
    state: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str | None] = mapped_column(Text)
    generator: Mapped[str | None] = mapped_column(Text)
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, server_default=_EMPTY_JSON_ARRAY)
    mode: Mapped[str | None] = mapped_column(Text)  # assistant only (migration 0005)
    check_result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    case_analysis: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # closed values only (PRD D25)
    # v2.3.0 (migration 0006): files sent with a doc_check question; no FK, the files expire after 24 h
    attachment_ids: Mapped[list[UUID]] = mapped_column(
        ARRAY(PgUUID(as_uuid=True)), nullable=False, server_default=text("'{}'::uuid[]")
    )
    doc_check: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # phrases, unit ids, numbers; never file text
    context: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    analysis: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    first_draft: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    system_warnings: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=_EMPTY_JSON_ARRAY
    )
    effective_note: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    partial_refusal: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    as_of: Mapped[date | None] = mapped_column(Date)
    error: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    tries: Mapped[int | None] = mapped_column(SmallInteger)
    fallback: Mapped[bool | None] = mapped_column(Boolean)
    cache_hit: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    usage_model: Mapped[str | None] = mapped_column(Text)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    completion_tokens: Mapped[int | None] = mapped_column(Integer)
    llm_calls: Mapped[int | None] = mapped_column(SmallInteger)
    ms_queue_wait: Mapped[float | None] = mapped_column(REAL)
    ms_retrieval: Mapped[float | None] = mapped_column(REAL)
    ms_total: Mapped[float | None] = mapped_column(REAL)
    ms_facts: Mapped[float | None] = mapped_column(REAL)  # case analysis: fact extraction
    config_version: Mapped[str | None] = mapped_column(Text)  # set on assistant rows
    created_at: Mapped[datetime] = _created_at()
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (CheckConstraint("score IN (-1, 1)", name="score"),)

    # one feedback per answer
    message_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True
    )
    score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    note: Mapped[str | None] = mapped_column(Text)  # PII masked
    created_at: Mapped[datetime] = _created_at()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Attachment(Base):
    """Text read from a user's file (PRD appendix E.8, D38). The file itself is never stored."""

    __tablename__ = "attachments"
    __table_args__ = (CheckConstraint("status IN ('processing', 'ready', 'failed')", name="status"),)

    id: Mapped[UUID] = mapped_column(PgUUID(as_uuid=True), primary_key=True, server_default=_UUID_DEFAULT)
    conversation_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    idx: Mapped[int] = mapped_column(SmallInteger, nullable=False)  # "Tệp n" in the conversation
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    media_type: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    pages: Mapped[int | None] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float | None] = mapped_column(REAL)
    warnings: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, server_default=_EMPTY_JSON_ARRAY)
    error: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    sha256: Mapped[str] = mapped_column(Text, nullable=False)  # of the original file, which is not kept
    created_at: Mapped[datetime] = _created_at()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class AttachmentChunk(Base):
    __tablename__ = "attachment_chunks"

    attachment_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("attachments.id", ondelete="CASCADE"), primary_key=True
    )
    chunk_id: Mapped[str] = mapped_column(Text, primary_key=True)  # F{idx}.P{page}.C{ord}
    page: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    ord: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    # `edited` before `text`: inside the class body the column `text` hides sqlalchemy's text()
    edited: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    text: Mapped[str] = mapped_column(Text, nullable=False)  # PII masked
    confidence: Mapped[float | None] = mapped_column(REAL)
    bbox: Mapped[list[int] | None] = mapped_column(JSONB)  # pixels of the deskewed page (phase 2)


class Passage(Base):
    """Dense vectors moved from `faiss.index`. Exact search only: no ANN index (PRD D2)."""

    __tablename__ = "passages"

    id: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. L91_2025.D23.K1
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)  # position in meta.json["ids"]
    doc_id: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Any] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)

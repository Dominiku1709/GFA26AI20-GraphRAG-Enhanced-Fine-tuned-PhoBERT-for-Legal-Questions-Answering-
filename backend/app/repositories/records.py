"""Storage records shared by the in-memory (mock) and PostgreSQL repositories; they mirror PRD 9.1."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID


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
    mode: str | None = None  # assistant only: lookup | case_analysis | doc_check
    citations: list[dict[str, Any]] = field(default_factory=list)
    check_result: dict[str, Any] | None = None
    case_analysis: dict[str, Any] | None = None
    attachment_ids: list[UUID] = field(default_factory=list)
    doc_check: dict[str, Any] | None = None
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
    ms_facts: float | None = None
    config_version: str | None = None
    completed_at: datetime | None = None
    seq: int = 0  # insertion order (messages.seq), breaks created_at ties


@dataclass
class AttachmentRecord:
    id: UUID
    conversation_id: UUID
    user_id: UUID
    idx: int
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    created_at: datetime
    expires_at: datetime
    status: str = "processing"
    pages: int | None = None
    confidence: float | None = None
    warnings: list[dict[str, Any]] = field(default_factory=list)
    error: dict[str, Any] | None = None


@dataclass
class ChunkRecord:
    chunk_id: str
    page: int
    ord: int
    text: str  # PII masked
    confidence: float | None = None
    bbox: list[int] | None = None
    edited: bool = False


@dataclass
class FeedbackRecord:
    message_id: UUID
    score: int
    note: str | None
    created_at: datetime
    updated_at: datetime

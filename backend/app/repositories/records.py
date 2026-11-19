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
    mode: str | None = None  # assistant only: lookup | case_analysis
    citations: list[dict[str, Any]] = field(default_factory=list)
    check_result: dict[str, Any] | None = None
    case_analysis: dict[str, Any] | None = None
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
class FeedbackRecord:
    message_id: UUID
    score: int
    note: str | None
    created_at: datetime
    updated_at: datetime

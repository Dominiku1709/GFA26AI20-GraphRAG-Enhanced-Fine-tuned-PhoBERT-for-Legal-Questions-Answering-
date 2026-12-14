"""SSE event payloads (contract `x-sse-events`, API_CONTRACT.md section 4.3)."""

from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.core.errors import ErrorCode
from app.schemas.common import ApiModel
from app.schemas.message import Timings, UserMessage


class Stage(StrEnum):
    queued = "queued"
    analyzing = "analyzing"
    extracting_facts = "extracting_facts"  # v2.2.0, case analysis only
    retrieving = "retrieving"
    expanding_graph = "expanding_graph"
    generating = "generating"
    verifying = "verifying"
    regenerating = "regenerating"
    fallback = "fallback"
    checking_references = "checking_references"  # v2.3.0, doc_check only


class SseMessageCreated(ApiModel):
    user_message: UserMessage
    assistant_message_id: UUID


class SseStatus(ApiModel):
    stage: Stage
    queue_position: Annotated[int, Field(ge=1)] | None
    eta_seconds: Annotated[int, Field(ge=0)] | None


class SseDone(ApiModel):
    assistant_message_id: UUID
    timings_ms: Timings


class SseError(ApiModel):
    assistant_message_id: UUID
    code: ErrorCode
    message: str

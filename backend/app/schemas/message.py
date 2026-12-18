from datetime import date
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, RootModel, field_validator
from pydantic_core import PydanticCustomError

from app.core.errors import ErrorCode
from app.schemas.case import AnswerMode, CaseAnalysis
from app.schemas.common import ApiModel, CheckIssueCode, InForceStatus, UnitIdString, UtcDateTime
from app.schemas.doc_check import DocCheckResult
from app.schemas.feedback import Feedback

MAX_QUESTION_CHARS = 1000  # contract SendMessageRequest.content.maxLength
MAX_ATTACHMENTS_PER_MESSAGE = 5  # contract SendMessageRequest.attachment_ids.maxItems (v2.3.0)


class Generator(StrEnum):
    llm = "llm"
    extractive = "extractive"


class MessageState(StrEnum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


class AnswerStatus(StrEnum):
    answered = "answered"
    fallback = "fallback"
    refused = "refused"
    chitchat = "chitchat"  # v2.1.0: small talk, fixed reply (PRD appendix D)


class SendMessageRequest(ApiModel):
    content: Annotated[str, Field(min_length=1, max_length=MAX_QUESTION_CHARS)]
    generator: Generator = Generator.llm
    mode: AnswerMode = AnswerMode.lookup
    debug: bool = False
    attachment_ids: list[UUID] = []  # v2.3.0; over MAX_ATTACHMENTS_PER_MESSAGE -> ATTACHMENT_LIMIT (rule 23)

    @field_validator("content")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise PydanticCustomError("input_empty", "Question is empty after trimming whitespace")
        return value


class UserMessage(ApiModel):
    id: UUID
    conversation_id: UUID
    role: Literal["user"]
    content: str
    created_at: UtcDateTime


class CitationSource(StrEnum):
    first_stage = "first_stage"
    graph = "graph"
    attached = "attached"  # v2.2.0, case analysis only


class GraphDirection(StrEnum):
    outgoing = "outgoing"
    incoming = "incoming"
    outgoing_2hop = "outgoing_2hop"
    incoming_2hop = "incoming_2hop"
    concept = "concept"
    delegation = "delegation"
    sibling = "sibling"


class GraphReason(ApiModel):
    seed: UnitIdString | None
    direction: GraphDirection
    via: str | None


class Citation(ApiModel):
    id: UnitIdString
    location: str
    document_id: str
    document_title: str
    document_short_title: str
    text: str
    status: InForceStatus
    effective_from: date | None
    source: CitationSource
    reason: GraphReason | None


class SystemWarningCode(StrEnum):
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE"
    LLM_FAILED = "LLM_FAILED"
    CACHE_UNAVAILABLE = "CACHE_UNAVAILABLE"


class SystemWarning(ApiModel):
    code: SystemWarningCode
    message: str


class Usage(ApiModel):
    model: str
    prompt_tokens: Annotated[int, Field(ge=0)]
    completion_tokens: Annotated[int, Field(ge=0)]
    llm_calls: Annotated[int, Field(ge=0, le=3)]


class Timings(ApiModel):
    queue_wait: float
    retrieval: float
    total: float


class QuestionType(StrEnum):
    effectiveness = "effectiveness"
    comparison = "comparison"
    deadline_or_number = "deadline_or_number"
    penalty = "penalty"
    definition = "definition"
    prohibited_act = "prohibited_act"
    condition = "condition"
    rights_obligations = "rights_obligations"
    other = "other"


class AnalysisEntity(ApiModel):
    label: str
    text: str
    canonical: str | None


class QuestionAnalysis(ApiModel):
    normalized_question: str
    retrieval_query: str
    question_type: QuestionType
    document_hint: str | None
    explicit_refs: list[UnitIdString]
    entities: list[AnalysisEntity]
    as_of: date
    no_diacritics: bool


class ContextItem(ApiModel):
    id: UnitIdString
    location: str
    source: CitationSource
    reason: GraphReason | None
    text: str


class CheckIssue(ApiModel):
    code: CheckIssueCode
    sentence_index: Annotated[int, Field(ge=0)]
    target: str | None
    score: float | None
    message: str


class CitationCheck(ApiModel):
    passed: bool
    refused: bool
    partial_refusal: bool
    self_written_refusal: bool
    errors: list[CheckIssue]
    warnings: list[CheckIssue]
    cited_ids: list[UnitIdString]


class DraftCheck(ApiModel):
    content: str
    check: CitationCheck


class DebugInfo(ApiModel):
    analysis: QuestionAnalysis
    context: list[ContextItem]
    check: CitationCheck | None  # null for case analysis (v2.2.0)
    first_draft: DraftCheck | None
    tries: Annotated[int, Field(ge=0, le=2)]
    fallback: bool


class MessageError(ApiModel):
    code: ErrorCode
    message: str


class AssistantMessage(ApiModel):
    id: UUID
    conversation_id: UUID
    role: Literal["assistant"]
    reply_to: UUID
    state: MessageState
    status: AnswerStatus | None
    generator: Generator | None
    content: str | None
    effective_note: str
    partial_refusal: bool
    as_of: date | None
    citations: list[Citation]
    system_warnings: list[SystemWarning]
    cache_hit: bool
    usage: Usage | None
    timings_ms: Timings | None
    feedback: Feedback | None
    error: MessageError | None
    debug: DebugInfo | None
    created_at: UtcDateTime
    completed_at: UtcDateTime | None
    mode: AnswerMode
    case_analysis: CaseAnalysis | None
    attachment_ids: list[UUID]  # v2.3.0; [] when none
    doc_check: DocCheckResult | None  # v2.3.0; null outside doc_check


class Message(RootModel[Annotated[UserMessage | AssistantMessage, Field(discriminator="role")]]):
    pass


class MessagePage(ApiModel):
    items: list[Message]
    next_cursor: str | None

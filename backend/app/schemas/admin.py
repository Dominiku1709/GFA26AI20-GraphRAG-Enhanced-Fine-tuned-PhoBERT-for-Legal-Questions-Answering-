from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import ConfigDict, Field

from app.schemas.common import ApiModel, UnitIdString, UtcDateTime
from app.schemas.feedback import FeedbackScore
from app.schemas.message import AnswerStatus, CheckIssueCode, Generator


class AdminLoginRequest(ApiModel):
    username: Annotated[str, Field(min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=1, max_length=256)]


class AdminToken(ApiModel):
    access_token: str
    token_type: Literal["bearer"]
    expires_at: UtcDateTime
    username: str


class AdminMe(ApiModel):
    username: str
    expires_at: UtcDateTime


class AdminFeedbackEntry(ApiModel):
    message_id: UUID
    conversation_id: UUID
    score: FeedbackScore
    note: str | None
    question: str
    answer: str
    status: AnswerStatus
    generator: Generator
    cited_ids: list[UnitIdString]
    answered_at: UtcDateTime
    feedback_at: UtcDateTime


class AdminFeedbackPage(ApiModel):
    items: list[AdminFeedbackEntry]
    next_cursor: str | None


class StatsPeriod(ApiModel):
    model_config = ConfigDict(extra="forbid", validate_by_name=True, validate_by_alias=True)

    from_: date = Field(alias="from")
    to: date


class StatsQuestions(ApiModel):
    total: int
    answered: int
    fallback: int
    refused: int
    failed: int
    partial_refusal: int
    cache_hits: int
    chitchat: int  # v2.1.0: small talk, excluded from every other number


class StatsGenerator(ApiModel):
    llm: int
    extractive: int


class StatsFeedback(ApiModel):
    up: int
    down: int


class StatsGraph(ApiModel):
    answers_with_graph_context: int
    answers_citing_graph: int
    graph_context_rate: Annotated[float, Field(ge=0, le=1)] | None
    graph_citation_rate: Annotated[float, Field(ge=0, le=1)] | None


class StatsTokens(ApiModel):
    prompt_avg: float | None
    prompt_p95: float | None
    completion_avg: float | None


class StatsLatency(ApiModel):
    total_p50: float | None
    total_p95: float | None
    retrieval_p50: float | None
    retrieval_p95: float | None
    queue_wait_p95: float | None


class AdminStats(ApiModel):
    period: StatsPeriod
    questions: StatsQuestions
    generator: StatsGenerator
    feedback: StatsFeedback
    graph: StatsGraph
    tokens: StatsTokens
    latency_ms: StatsLatency
    llm_calls_avg: float | None
    check_issues: dict[CheckIssueCode, int]

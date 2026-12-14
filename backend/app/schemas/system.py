from datetime import date
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field

from app.schemas.common import ApiModel, UtcDateTime

SHA12_PATTERN = r"^[0-9a-f]{12}$"


class ComponentState(StrEnum):
    up = "up"
    down = "down"
    loading = "loading"
    disabled = "disabled"


class ComponentHealth(ApiModel):
    state: ComponentState
    # Optional in the contract (only `state` is required); still always serialized.
    latency_ms: float | None = None
    detail: str | None = None


class HealthComponents(ApiModel):
    postgres: ComponentHealth
    neo4j: ComponentHealth
    redis: ComponentHealth
    ollama: ComponentHealth
    engine: ComponentHealth


class Health(ApiModel):
    status: Literal["ok", "degraded", "down"]
    components: HealthComponents
    checked_at: UtcDateTime


class MetaLlm(ApiModel):
    model: str
    digest: str


class MetaCorpus(ApiModel):
    cutoff_date: date
    document_count: int
    in_force_document_count: int
    passage_count: int


class MetaLimits(ApiModel):
    max_question_chars: int
    questions_per_minute: int
    max_queue: int


class MetaTexts(ApiModel):
    disclaimer: str
    refusal: str
    attachment_privacy_notice: str  # v2.3.0
    doc_check_disclaimer: str  # v2.3.0


class MetaCaseAnalysis(ApiModel):
    enabled: bool
    experimental: Literal[True]
    prompt_sha_facts: Annotated[str, Field(pattern=SHA12_PATTERN)]
    prompt_sha_irac: Annotated[str, Field(pattern=SHA12_PATTERN)]
    config_version: Annotated[str, Field(pattern=SHA12_PATTERN)]
    default_eta_seconds: Annotated[int, Field(ge=1)]
    refusal: str


class MetaAttachments(ApiModel):
    enabled: bool
    experimental: Literal[True]
    max_per_message: Annotated[int, Field(ge=1)]
    max_per_conversation: Annotated[int, Field(ge=1)]
    max_mb: Annotated[int, Field(ge=1)]
    max_pages: Annotated[int, Field(ge=1)]
    media_types: list[Literal["image/jpeg", "image/png", "application/pdf"]]
    ttl_hours: Annotated[int, Field(ge=1)]
    warn_confidence: Annotated[float, Field(ge=0, le=1)]


class MetaDocCheck(ApiModel):
    enabled: bool
    experimental: Literal[True]


class Meta(ApiModel):
    app_version: str
    api_version: str
    qa_mode: Literal["mock", "real"]
    llm: MetaLlm
    prompt_version: str
    prompt_sha: Annotated[str, Field(pattern=SHA12_PATTERN)]
    dense_encoder: str
    graph_backend: Literal["neo4j", "networkx"]
    corpus: MetaCorpus
    config_version: Annotated[str, Field(pattern=SHA12_PATTERN)]
    limits: MetaLimits
    texts: MetaTexts
    case_analysis: MetaCaseAnalysis | None  # v2.2.0; null until the case branch exists (C3)
    attachments: MetaAttachments | None  # v2.3.0; null until attachments exist (DK1)
    doc_check: MetaDocCheck | None  # v2.3.0; null until the document check exists (DK2)

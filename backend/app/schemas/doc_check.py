"""Document check result (contract v2.3.0, PRD appendix E.5 / E.7.2). No LLM: rule-based reference check."""

from typing import Annotated, Literal

from pydantic import Field

from app.schemas.common import ApiModel, ChunkId, UnitIdString

Count = Annotated[int, Field(ge=0)]


class DocCheckReference(ApiModel):
    phrase: str
    chunk_id: ChunkId
    unit_id: UnitIdString | None
    document_id: str | None
    result: Literal["ok", "expired", "not_found", "out_of_corpus", "unresolved"]
    evidence_unit_id: UnitIdString | None
    replaced_by: str | None
    message: str


class DocCheckNumber(ApiModel):
    value: str
    chunk_id: ChunkId
    reference_phrase: str | None
    unit_id: UnitIdString | None
    expected: str | None
    result: Literal["match", "mismatch", "not_checkable"]
    message: str


class DocCheckSummary(ApiModel):
    total: Count
    ok: Count
    expired: Count
    not_found: Count
    out_of_corpus: Count
    unresolved: Count
    numbers_match: Count
    numbers_mismatch: Count


class DocCheckResult(ApiModel):
    references: list[DocCheckReference]
    numbers: list[DocCheckNumber]
    summary: DocCheckSummary

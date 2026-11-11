from datetime import date
from enum import StrEnum

from app.schemas.common import ApiModel, InForceStatus, UnitIdString


class DocumentType(StrEnum):
    law = "law"
    resolution = "resolution"
    decree = "decree"
    circular = "circular"


class DocumentLayer(StrEnum):
    core = "core"
    supplementary = "supplementary"
    historical = "historical"


class Document(ApiModel):
    doc_id: str
    title: str
    short_title: str
    number: str
    type: DocumentType
    issuer: str
    issued_date: date | None
    effective_from: date | None
    effective_to: date | None
    status: InForceStatus
    layer: DocumentLayer
    has_full_text: bool
    source_url: str | None


class DocumentList(ApiModel):
    items: list[Document]


class UnitLevel(StrEnum):
    chapter = "chapter"
    section = "section"
    article = "article"
    clause = "clause"
    point = "point"


class Unit(ApiModel):
    id: UnitIdString
    doc_id: str
    document_short_title: str
    level: UnitLevel
    number: str
    location: str
    heading: str
    path: list[str]
    text: str
    parent_id: UnitIdString | None
    children_ids: list[UnitIdString]
    status: InForceStatus


class OutlineNode(ApiModel):
    """Chapter → section → article tree; stops at articles (no clauses or points)."""

    id: UnitIdString
    level: UnitLevel
    number: str
    heading: str
    children: list["OutlineNode"]


class DocumentOutline(ApiModel):
    doc_id: str
    items: list[OutlineNode]

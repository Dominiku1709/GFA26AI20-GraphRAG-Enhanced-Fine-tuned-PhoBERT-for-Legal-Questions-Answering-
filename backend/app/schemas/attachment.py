"""Attachments (contract v2.3.0, PRD appendix E.7.2)."""

from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import ApiModel, ChunkId, UtcDateTime
from app.schemas.message import MessageError

MAX_FILENAME_CHARS = 120
MAX_CHUNK_CHARS = 2000

Confidence = Annotated[float, Field(ge=0, le=1)]
MediaType = Literal["image/jpeg", "image/png", "application/pdf"]


class AttachmentWarningCode(StrEnum):
    ID_DOCUMENT = "ID_DOCUMENT"
    PERSONAL_DATA_LIST = "PERSONAL_DATA_LIST"
    LAW_TEXT = "LAW_TEXT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    NO_TEXT = "NO_TEXT"
    TRUNCATED_PAGES = "TRUNCATED_PAGES"


class AttachmentWarning(ApiModel):
    code: AttachmentWarningCode
    page: Annotated[int, Field(ge=1)] | None
    message: str


class Attachment(ApiModel):
    id: UUID
    conversation_id: UUID
    index: Annotated[int, Field(ge=1)]
    filename: Annotated[str, Field(max_length=MAX_FILENAME_CHARS)]
    media_type: MediaType
    size_bytes: Annotated[int, Field(ge=0)]
    pages: Annotated[int, Field(ge=1)] | None
    status: Literal["processing", "ready", "failed"]
    confidence: Confidence | None
    warnings: list[AttachmentWarning]
    error: MessageError | None
    created_at: UtcDateTime
    expires_at: UtcDateTime


class AttachmentList(ApiModel):
    items: list[Attachment]


class AttachmentChunk(ApiModel):
    chunk_id: ChunkId
    text: str
    edited: bool


class AttachmentTextPage(ApiModel):
    page: Annotated[int, Field(ge=1)]
    confidence: Confidence | None
    chunks: list[AttachmentChunk]


class AttachmentText(ApiModel):
    attachment_id: UUID
    pages: list[AttachmentTextPage]


class AttachmentTextUpdate(ApiModel):
    chunk_id: ChunkId
    text: Annotated[str, Field(min_length=1, max_length=MAX_CHUNK_CHARS)]

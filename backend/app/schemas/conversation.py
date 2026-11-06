from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.schemas.common import ApiModel, UtcDateTime


class ConversationCreate(ApiModel):
    title: Annotated[str, Field(max_length=120)] | None = None


class ConversationUpdate(ApiModel):
    title: Annotated[str, Field(min_length=1, max_length=120)]


class Conversation(ApiModel):
    id: UUID
    title: str | None
    message_count: Annotated[int, Field(ge=0)]
    created_at: UtcDateTime
    updated_at: UtcDateTime
    last_message_at: UtcDateTime | None


class ConversationPage(ApiModel):
    items: list[Conversation]
    next_cursor: str | None

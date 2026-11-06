import re
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BeforeValidator, Field

from app.schemas.common import ApiModel, UtcDateTime

FeedbackScore = Literal[-1, 1]


def _int_from_query(value: Any) -> Any:
    return int(value) if isinstance(value, str) and re.fullmatch(r"-?\d+", value) else value


# Query strings arrive as text; integer literals do not coerce on their own.
FeedbackScoreQuery = Annotated[FeedbackScore, BeforeValidator(_int_from_query)]


class FeedbackRequest(ApiModel):
    score: FeedbackScore
    note: Annotated[str, Field(max_length=500)] | None = None


class Feedback(ApiModel):
    message_id: UUID
    score: FeedbackScore
    note: str | None
    updated_at: UtcDateTime

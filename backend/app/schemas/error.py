from typing import Any

from pydantic.json_schema import SkipJsonSchema

from app.core.errors import ErrorCode
from app.schemas.common import ApiModel

__all__ = ["ErrorBody", "ErrorCode", "ErrorResponse"]


class ErrorBody(ApiModel):
    code: ErrorCode
    message: str
    # Optional and not nullable in the contract: omitted when absent.
    details: dict[str, Any] | SkipJsonSchema[None] = None
    request_id: str


class ErrorResponse(ApiModel):
    error: ErrorBody

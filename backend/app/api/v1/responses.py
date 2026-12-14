"""Error responses declared per operation, exactly as listed in `contract/openapi.yaml`."""

from typing import Any

from app.schemas.error import ErrorResponse

_DESCRIPTIONS = {
    401: "Missing, invalid or expired token (code `UNAUTHORIZED`) / wrong credentials (`INVALID_CREDENTIALS`)",
    404: "Resource does not exist or belongs to another user (code `NOT_FOUND`)",
    409: "Action not allowed in the current state (`INVALID_STATE`) / username already taken (`USERNAME_TAKEN`) / "
    "mode or feature unavailable (`MODE_UNAVAILABLE`) / attachment still being read (`ATTACHMENT_NOT_READY`)",
    410: "The attachment expired and its text was deleted (code `ATTACHMENT_EXPIRED`)",
    415: "Not a JPEG, PNG or PDF file (code `ATTACHMENT_TYPE`)",
    422: "Invalid input (codes `VALIDATION_ERROR`, `INPUT_EMPTY`, `INPUT_TOO_LONG`, `ATTACHMENT_NOT_ALLOWED`, "
    "`ATTACHMENT_REQUIRED`, `ATTACHMENT_LIMIT`, `ATTACHMENT_FAILED`)",
    429: "Too many requests (code `RATE_LIMITED`)",
    503: "Queue full or engine still loading (codes `BUSY`, `ENGINE_NOT_READY`)",
}


def errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    return {code: {"model": ErrorResponse, "description": _DESCRIPTIONS[code]} for code in codes}

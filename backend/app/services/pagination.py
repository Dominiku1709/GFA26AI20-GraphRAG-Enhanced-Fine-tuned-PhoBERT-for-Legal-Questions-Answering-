"""Opaque cursors (contract section 2: the client never builds or decodes them)."""

import base64
import binascii
import json
from typing import Any

from app.core.errors import MSG_VALIDATION, ApiError, ErrorCode


def encode_cursor(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str) -> dict[str, Any]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        payload = json.loads(raw)
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise invalid_cursor() from exc
    if not isinstance(payload, dict):
        raise invalid_cursor()
    return payload


def invalid_cursor() -> ApiError:
    return ApiError(
        ErrorCode.VALIDATION_ERROR,
        MSG_VALIDATION,
        422,
        details={"fields": [{"loc": ["query", "cursor"], "msg": "Invalid cursor"}]},
    )

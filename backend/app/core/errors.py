"""Every API error is an `ErrorResponse` (contract 8.1), including FastAPI's default 404/405/422."""

import logging
from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_var

logger = logging.getLogger(__name__)


class ErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INPUT_EMPTY = "INPUT_EMPTY"
    INPUT_TOO_LONG = "INPUT_TOO_LONG"
    NOT_FOUND = "NOT_FOUND"
    INVALID_STATE = "INVALID_STATE"
    RATE_LIMITED = "RATE_LIMITED"
    BUSY = "BUSY"
    ENGINE_NOT_READY = "ENGINE_NOT_READY"
    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    USERNAME_TAKEN = "USERNAME_TAKEN"
    MODE_UNAVAILABLE = "MODE_UNAVAILABLE"
    # v2.3.0, attachments (PRD appendix E.7.3)
    ATTACHMENT_NOT_ALLOWED = "ATTACHMENT_NOT_ALLOWED"
    ATTACHMENT_REQUIRED = "ATTACHMENT_REQUIRED"
    ATTACHMENT_LIMIT = "ATTACHMENT_LIMIT"
    ATTACHMENT_TYPE = "ATTACHMENT_TYPE"
    ATTACHMENT_NOT_READY = "ATTACHMENT_NOT_READY"
    ATTACHMENT_EXPIRED = "ATTACHMENT_EXPIRED"
    ATTACHMENT_FAILED = "ATTACHMENT_FAILED"
    INTERNAL = "INTERNAL"


MSG_VALIDATION = "Dữ liệu gửi lên không hợp lệ."
MSG_INPUT_EMPTY = "Câu hỏi không được để trống."
MSG_NOT_FOUND = "Không tìm thấy tài nguyên yêu cầu."
MSG_METHOD_NOT_ALLOWED = "Phương thức không được hỗ trợ cho đường dẫn này."
MSG_UNAUTHORIZED = "Phiên đăng nhập không hợp lệ hoặc đã hết hạn."
MSG_INTERNAL = "Đã xảy ra lỗi hệ thống. Vui lòng thử lại."


class ApiError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int,
        *,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        self.headers = headers


def not_found(message: str = MSG_NOT_FOUND) -> ApiError:
    return ApiError(ErrorCode.NOT_FOUND, message, 404)


def error_body(code: ErrorCode, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code.value, "message": message, "request_id": request_id_var.get()}
    if details is not None:
        error["details"] = details
    return {"error": error}


def error_response(
    code: ErrorCode,
    message: str,
    status_code: int,
    *,
    details: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(error_body(code, message, details), status_code=status_code, headers=headers)


async def _api_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    return error_response(exc.code, exc.message, exc.status_code, details=exc.details, headers=exc.headers)


_HTTP_STATUS_CODES = {
    401: (ErrorCode.UNAUTHORIZED, MSG_UNAUTHORIZED),
    404: (ErrorCode.NOT_FOUND, MSG_NOT_FOUND),
    405: (ErrorCode.NOT_FOUND, MSG_METHOD_NOT_ALLOWED),
}


async def _http_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 400:
        # FastAPI raises 400 for a body it cannot decode (e.g. not UTF-8); the contract has no 400,
        # so an unreadable body is an ordinary validation error.
        return error_response(ErrorCode.VALIDATION_ERROR, MSG_VALIDATION, 422)
    if exc.status_code in _HTTP_STATUS_CODES:
        code, message = _HTTP_STATUS_CODES[exc.status_code]
    elif exc.status_code >= 500:
        code, message = ErrorCode.INTERNAL, MSG_INTERNAL
    else:
        code, message = ErrorCode.VALIDATION_ERROR, MSG_VALIDATION
    return error_response(code, message, exc.status_code, headers=dict(exc.headers or {}) or None)


async def _validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = list(exc.errors())
    # A malformed id in the path means the resource does not exist (no 422 in the contract for those paths).
    if errors and all(err["loc"][0] == "path" for err in errors):
        return error_response(ErrorCode.NOT_FOUND, MSG_NOT_FOUND, 404)
    for err in errors:
        if tuple(err["loc"]) != ("body", "content"):
            continue
        if err["type"] in ("string_too_short", "input_empty"):
            return error_response(ErrorCode.INPUT_EMPTY, MSG_INPUT_EMPTY, 422)
        if err["type"] == "string_too_long":
            length, limit = len(err["input"]), err["ctx"]["max_length"]
            return error_response(
                ErrorCode.INPUT_TOO_LONG,
                f"Câu hỏi dài {length} ký tự, quá giới hạn {limit}. Hãy rút gọn.",
                422,
                details={"length": length, "max": limit},
            )
    fields = [{"loc": list(err["loc"]), "msg": err["msg"]} for err in errors]
    return error_response(ErrorCode.VALIDATION_ERROR, MSG_VALIDATION, 422, details={"fields": fields})


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)

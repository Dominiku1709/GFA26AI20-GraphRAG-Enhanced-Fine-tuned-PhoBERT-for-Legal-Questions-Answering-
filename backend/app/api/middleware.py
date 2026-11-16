"""Pure ASGI middlewares (no BaseHTTPMiddleware, so SSE streams pass through untouched)."""

import logging
import time
from contextvars import ContextVar
from typing import get_args

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import MockScenarioName
from app.core.errors import MSG_INTERNAL, ErrorCode, error_response
from app.core.logging import accept_request_id, request_id_var

logger = logging.getLogger(__name__)

MOCK_SCENARIO_HEADER = "X-Mock-Scenario"
mock_scenario_var: ContextVar[str | None] = ContextVar("mock_scenario", default=None)
_MOCK_SCENARIOS = frozenset(get_args(MockScenarioName))


class RequestIdMiddleware:
    """Sets the request id, echoes it as `X-Request-Id`, turns unhandled errors into `INTERNAL`, and writes the access
    log line: method, path (no query string), status, duration. No client address (PRD 11.1)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = accept_request_id(Headers(scope=scope).get("x-request-id"))
        token = request_id_var.set(request_id)
        started = False
        status = 500
        began = time.perf_counter()

        async def send_with_request_id(message: Message) -> None:
            nonlocal started, status
            if message["type"] == "http.response.start":
                started = True
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-Id"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            logger.exception("Unhandled error")
            if started:
                raise
            await error_response(ErrorCode.INTERNAL, MSG_INTERNAL, 500)(scope, receive, send_with_request_id)
        finally:
            elapsed_ms = (time.perf_counter() - began) * 1000
            logger.info("%s %s %d %.0fms", scope["method"], scope["path"], status, elapsed_ms)
            request_id_var.reset(token)


class MockScenarioMiddleware:
    """Reads `X-Mock-Scenario` (dev + mock only, PRD 10.1). Not part of the contract, so not a route parameter."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        value = Headers(scope=scope).get(MOCK_SCENARIO_HEADER.lower())
        if value is not None and value not in _MOCK_SCENARIOS:
            logger.warning("Ignoring unknown %s: %r", MOCK_SCENARIO_HEADER, value)
            value = None
        token = mock_scenario_var.set(value)
        try:
            await self.app(scope, receive, send)
        finally:
            mock_scenario_var.reset(token)

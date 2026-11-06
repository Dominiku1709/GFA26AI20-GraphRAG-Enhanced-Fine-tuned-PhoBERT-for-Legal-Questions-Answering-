"""Logging setup and the per-request id (PRD 11.5). JSON log format comes in S3."""

import logging
import re
from contextvars import ContextVar
from uuid import uuid4

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

_REQUEST_ID_RE = re.compile(r"[A-Za-z0-9._:-]{1,128}")


def new_request_id() -> str:
    return f"req-{uuid4().hex[:12]}"


def accept_request_id(incoming: str | None) -> str:
    """Echo a client-supplied `X-Request-Id` when it is safe to log, otherwise generate one."""
    if incoming and _REQUEST_ID_RE.fullmatch(incoming):
        return incoming
    return new_request_id()


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


def setup_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s"))
    handler.addFilter(_RequestIdFilter())
    root = logging.getLogger("app")
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
    root.propagate = False

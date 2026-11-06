"""What the QA service needs from one engine run, already in contract vocabulary (API_CONTRACT.md section 9)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

StageCallback = Callable[[str], None]


@dataclass
class EngineAnswer:
    status: str
    generator: str
    content: str
    citations: list[dict[str, Any]]
    check: dict[str, Any]
    context: list[dict[str, Any]]
    analysis: dict[str, Any]
    first_draft: dict[str, Any] | None
    system_warnings: list[dict[str, Any]]
    effective_note: str
    partial_refusal: bool
    as_of: date
    tries: int
    fallback: bool
    usage: dict[str, Any]
    retrieval_ms: float

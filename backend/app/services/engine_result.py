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
    check: dict[str, Any] | None  # CitationCheck; None for case analysis (case_analysis.check)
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
    # case analysis (contract v2.2.0); defaults keep cached lookup answers readable
    mode: str = "lookup"
    case_analysis: dict[str, Any] | None = None
    facts_ms: float | None = None

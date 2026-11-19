"""Case samples and the per-question MockLLM for the ported Ch.20B tests (C2.4)."""

import json
from pathlib import Path
from typing import Any

CASE_DIR = Path(__file__).resolve().parents[2] / "case"
MOCK_LLM = CASE_DIR / "mock_llm.jsonl"
CASES = [json.loads(x) for x in (CASE_DIR / "cases_mau.jsonl").read_text(encoding="utf-8").splitlines() if x]


def mock_llm() -> Any:
    """A fresh MockLLM per question, as the app makes one LLM object per request (PRD 8.7.3)."""
    from app.engine.llm_backends import MockLLM

    return MockLLM(MOCK_LLM)


def case_question(cid: str) -> str:
    return next(c["cau_hoi"] for c in CASES if c["id"] == cid)

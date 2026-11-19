"""Shared engine for the ported Ch.20B tests (C2.4): LegalQA with BM25 only (as in the research tests) + CaseEngine."""

from typing import Any

import pytest


@pytest.fixture(scope="session")
def engine() -> Any:
    from app.engine.case.case_pipeline import CaseEngine
    from app.engine.pipeline import LegalQA

    return CaseEngine(LegalQA())

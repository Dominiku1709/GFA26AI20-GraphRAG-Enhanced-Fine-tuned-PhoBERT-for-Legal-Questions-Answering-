"""LookupEngine without the real model: a fake `LegalQA` returns engine-shaped output (pipeline.answer)."""

import asyncio
import urllib.error
from datetime import date
from typing import Any

import pytest

from app.core.config import Settings
from app.schemas.message import Citation, DebugInfo, SystemWarning, Usage
from app.services.lookup_engine import LookupEngine, llm_warning

SEED = "L91_2025.D23.K1"
GRAPH = "L91_2025.D2.K4"


def engine_output(generator: str) -> dict[str, Any]:
    llm = generator == "llm"
    check = {
        "tu_choi": False,
        "tu_choi_mot_phan": False,
        "tu_choi_tu_viet": False,
        "loi": [],
        "canh_bao": [("W1", 2, "cau khong co trich dan", "Câu không có mã"), ("W2", 1, 0.41, "ho tro tu vung thap")],
        "trich_dan": ["L91_2025.D2", SEED],
        "dat": True,
    }
    first_check = {**check, "dat": False, "loi": [("E6", 1, 0.18, "x"), ("E4", 1, "72 giờ", "y")]}
    return {
        "question": "q",
        "as_of": "2026-11-13",
        "trang_thai": "tra_loi" if llm else "du_phong",
        "answer": "Trả lời [L91_2025.D23.K1].\n\nThông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý.",
        "luu_y_hieu_luc": "",
        "citations": [
            {
                "id": SEED,
                "vi_tri": "khoản 1 Điều 23 Luật BVDLCN 2025",
                "van_ban": "Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15",
                "text": "Nội dung",
                "status": "con_hieu_luc",
                "hieu_luc_tu": "2026-01-01",
                "nguon": "tang1",
                "ly_do": None,
            },
            {  # parent of a context passage: the engine leaves nguon/ly_do empty
                "id": "L91_2025.D2",
                "vi_tri": "Điều 2 Luật BVDLCN 2025",
                "van_ban": "Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15",
                "text": "Giải thích từ ngữ",
                "status": "con_hieu_luc",
                "hieu_luc_tu": "2026-01-01",
                "nguon": None,
                "ly_do": None,
            },
        ],
        "context": [
            {"id": SEED, "nguon": "tang1", "ly_do": None},
            {"id": GRAPH, "nguon": "do_thi", "ly_do": {"hat_giong": SEED, "chieu": "ra", "qua": GRAPH}},
        ],
        "analysis": {
            "question": "q",
            "text_norm": "bị lộ dữ liệu",
            "text_truy_hoi": "bị lộ dữ liệu",
            "refs": [],
            "doc_hint": None,
            "entities": [{"label": "KHAI_NIEM", "text": "dữ liệu", "canon": "dữ liệu cá nhân"}],
            "as_of": "2026-11-13",
            "qtype": "thoi_han_con_so",
            "no_diacritics": False,
        },
        "check": check,
        "first": {"answer": "Nháp", "check": first_check},
        "tries": 2 if llm else 1,
        "fallback": False,
        "usage": {
            "model": "ollama:qwen3.5:4b" if llm else "extractive",
            "in_tok": 3000 if llm else 0,
            "out_tok": 500 if llm else 0,
            "lan_goi": [{}, {}] if llm else [],
        },
        "ms": {"retrieval": 12.3, "total": 4567.8},
    }


class FakeQA:
    short = {"L91_2025": "Luật BVDLCN 2025"}
    text = {SEED: "Luật BVDLCN 2025 > Điều 23 > Khoản 1: ...", GRAPH: "Luật BVDLCN 2025 > Điều 2 > Khoản 4: ..."}

    def __init__(self, fail_with: Exception | None = None, fail_on: str = "generating") -> None:
        self.fail_with = fail_with
        self.fail_on = fail_on
        self.calls: list[str] = []

    def answer(self, question: str, *, generator: str, today: date, on_stage: Any = None) -> dict[str, Any]:
        self.calls.append(generator)
        stage = on_stage or (lambda _name: None)
        for name in ("analyzing", "retrieving", "expanding_graph"):
            stage(name)
            if self.fail_with and self.fail_on == name:
                raise self.fail_with
        if generator == "llm":
            stage("generating")
            if self.fail_with and self.fail_on == "generating":
                raise self.fail_with
            stage("verifying")
            stage("regenerating")
            if self.fail_with:
                raise self.fail_with
            stage("verifying")
        return engine_output(generator)


def make_engine(qa: FakeQA) -> LookupEngine:
    engine = LookupEngine(Settings(_env_file=None))  # type: ignore[call-arg]
    engine._qa = qa
    return engine


async def ask(engine: LookupEngine, generator: str) -> tuple[Any, list[str]]:
    stages: list[str] = []
    answer = await engine.answer(
        "q", generator=generator, scenario="", today=date(2026, 11, 13), on_stage=stages.append
    )
    await asyncio.sleep(0)  # stage callbacks are scheduled with call_soon_threadsafe
    return answer, stages


async def test_llm_answer_maps_to_contract() -> None:
    engine = make_engine(FakeQA())
    answer, stages = await ask(engine, "llm")
    assert stages == [
        "analyzing",
        "retrieving",
        "expanding_graph",
        "generating",
        "verifying",
        "regenerating",
        "verifying",
    ]
    assert (answer.status, answer.generator, answer.as_of, answer.tries) == ("answered", "llm", date(2026, 11, 13), 2)
    assert Usage.model_validate(answer.usage).llm_calls == 2
    citations = [Citation.model_validate(c) for c in answer.citations]
    assert [(c.source.value, c.document_short_title) for c in citations] == [
        ("first_stage", "Luật BVDLCN 2025"),
        ("graph", "Luật BVDLCN 2025"),  # from the first context passage under L91_2025.D2 (a graph passage)
    ]
    assert citations[1].reason is not None and citations[1].reason.seed is not None
    debug = DebugInfo.model_validate(
        {
            "analysis": answer.analysis,
            "context": answer.context,
            "check": answer.check,
            "first_draft": answer.first_draft,
            "tries": answer.tries,
            "fallback": answer.fallback,
        }
    )
    assert debug.analysis.question_type.value == "deadline_or_number"
    assert debug.context[1].reason is not None and debug.context[1].reason.direction.value == "outgoing"
    w1, w2 = debug.check.warnings
    assert (w1.target, w1.score, w2.target, w2.score) == ("Câu không có mã", None, None, 0.41)
    assert debug.first_draft is not None
    e6, e4 = debug.first_draft.check.errors
    assert (e6.score, e6.target, e4.target) == (0.18, None, "72 giờ")
    engine.close()


async def test_extractive_has_no_first_draft() -> None:
    engine = make_engine(FakeQA())
    answer, stages = await ask(engine, "extractive")
    assert stages == ["analyzing", "retrieving", "expanding_graph"]
    assert (answer.status, answer.generator, answer.first_draft, answer.system_warnings) == (
        "fallback",
        "extractive",
        None,
        [],
    )
    engine.close()


@pytest.mark.parametrize(
    ("error", "fail_on", "code"),
    [
        (urllib.error.URLError(ConnectionRefusedError(10061, "refused")), "generating", "LLM_UNAVAILABLE"),
        (urllib.error.HTTPError("http://x", 500, "boom", {}, None), "generating", "LLM_FAILED"),  # type: ignore[arg-type]
        (TimeoutError("timed out"), "generating", "LLM_FAILED"),
        (urllib.error.URLError(ConnectionRefusedError(10061, "refused")), "regenerating", "LLM_FAILED"),
    ],
)
async def test_llm_error_falls_back_to_extractive(error: Exception, fail_on: str, code: str) -> None:
    qa = FakeQA(fail_with=error, fail_on=fail_on)
    engine = make_engine(qa)
    answer, stages = await ask(engine, "llm")
    assert qa.calls == ["llm", "extractive"]
    assert stages[-1] == "fallback"
    assert answer.generator == "extractive"
    assert [SystemWarning.model_validate(w).code.value for w in answer.system_warnings] == [code]
    engine.close()


async def test_non_llm_error_is_raised() -> None:
    engine = make_engine(FakeQA(fail_with=RuntimeError("neo4j down"), fail_on="expanding_graph"))
    with pytest.raises(RuntimeError):
        await ask(engine, "llm")  # failed before the LLM call: a real failure, no fallback
    assert llm_warning(RuntimeError(), "retrieving") is None
    engine.close()


def test_citation_origin_parent_or_child_of_context() -> None:
    """Lookup may cite the parent of a context passage, the case branch also a child (expand_ids): no StopIteration."""
    from app.services.lookup_engine import _origin

    context = [{"id": "L91_2025.D9.K4", "nguon": "tang1", "ly_do": None}]
    child = {"id": "L91_2025.D9.K4.Pd", "nguon": None}
    parent = {"id": "L91_2025.D9", "nguon": None}
    assert _origin(child, context) is context[0] and _origin(parent, context) is context[0]

"""case_mapper on real CaseEngine output (PRD 8.7.6, appendix B): engine -> EngineAnswer -> stored record ->
AssistantMessage, validated against the contract. MockLLM / fake LLMs only, no Ollama."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.engine.answer_gen import DISCLAIMER
from app.engine.case.irac import REFUSAL_CASE
from app.engine.llm_backends import LLMError
from app.repositories.records import MessageRecord
from app.services.case_mapper import to_case_answer
from app.services.engine_result import EngineAnswer
from app.services.mappers import to_assistant_message
from app.services.qa_service import _fill_answer, _masked
from tests.helpers import assert_matches
from tests.unit.case.samples import case_question, mock_llm


class _FailingLLM:
    """Raises on the first call (`facts`) or only on the IRAC call."""

    def __init__(self, facts_ok: bool) -> None:
        self.facts_ok = facts_ok
        self.usage = {"model": "ollama:qwen3.5:4b", "in_tok": 0, "out_tok": 0, "lan_goi": []}

    def reset_usage(self) -> None:
        pass

    def generate(self, system: str, user: str, json_mode: bool = False, max_tokens: int = 800) -> str:
        if json_mode and self.facts_ok:
            return "{}"
        raise LLMError("URLError: <urlopen error [WinError 10061] connection refused>")

    def describe(self) -> str:
        return "failing"


def _answer(engine: Any, question: str, llm: Any) -> tuple[EngineAnswer, dict[str, Any]]:
    """Map, mask and store like QaService, then return the contract message as JSON."""
    answer = _masked(to_case_answer(engine.qa, engine.answer_case(question, llm=llm), DISCLAIMER))
    now = datetime.now(UTC)
    record = MessageRecord(
        id=uuid4(), conversation_id=uuid4(), role="assistant", content=None, created_at=now, reply_to=uuid4()
    )
    record.mode, record.ms_total, record.completed_at = "case_analysis", 1.0, now
    _fill_answer(record, answer)
    message = to_assistant_message(record, None, include_debug=True).model_dump(mode="json")
    assert_matches(message, "AssistantMessage")
    return answer, message


def test_answered(engine: Any) -> None:
    answer, m = _answer(engine, case_question("C02"), mock_llm())
    ca = m["case_analysis"]
    assert (m["mode"], m["status"], m["generator"], ca["label"]) == ("case_analysis", "answered", "llm", "violation")
    assert not ca["is_fallback_frame"] and not ca["refused_by_rule"] and ca["check"]["passed"]
    assert m["usage"]["llm_calls"] == 2 and m["system_warnings"] == []  # facts + one IRAC draft
    assert m["debug"]["check"] is None and m["debug"]["tries"] == 1 and m["debug"]["context"]
    assert (
        m["content"].startswith("Vấn đề: ")
        and "\n\nQuy định:\n- " in m["content"]
        and m["content"].endswith(DISCLAIMER)
    )
    assert {c["id"] for c in m["citations"]} >= {"L91_2025.D9.K4.Pd"} and answer.facts_ms is not None
    assert set(ca["facts"]["source"]) <= {"role", "domain", "data_type", "actions", "consent", "paid"}


def test_fallback_frame_keeps_last_llm_check(engine: Any) -> None:
    _, m = _answer(engine, case_question("C05"), mock_llm())
    ca = m["case_analysis"]
    assert (m["status"], m["generator"], ca["label"]) == ("fallback", "llm", "no_conclusion")
    assert ca["is_fallback_frame"] and ca["check"]["last_llm_attempt"] is not None
    assert all(item["verdict"] == "unclear" for item in ca["application"]) and m["debug"]["fallback"]


def test_refused_by_rule_without_llm(engine: Any) -> None:
    _, m = _answer(engine, case_question("C16"), None)
    ca = m["case_analysis"]
    assert (m["status"], m["generator"], ca["label"]) == ("refused", "extractive", "out_of_scope")
    assert ca["refused_by_rule"] and m["citations"] == [] and m["usage"]["model"] == "extractive"
    assert REFUSAL_CASE in m["content"] and DISCLAIMER not in m["content"]


def test_rule_frame_with_extractive(engine: Any) -> None:
    _, m = _answer(engine, case_question("C02"), None)
    assert (m["status"], m["generator"], m["usage"]["llm_calls"]) == ("fallback", "extractive", 0)
    assert m["case_analysis"]["check"]["last_llm_attempt"] is None


def test_llm_down_gives_frame_and_warning(engine: Any) -> None:
    for facts_ok, code in ((False, "LLM_UNAVAILABLE"), (True, "LLM_FAILED")):
        _, m = _answer(engine, case_question("C02"), _FailingLLM(facts_ok))
        assert m["status"] == "fallback" and [w["code"] for w in m["system_warnings"]] == [code]
        assert m["generator"] == "extractive"  # the frame is rule-based, as lookup reports after an LLM failure
        assert m["case_analysis"]["is_fallback_frame"]


def test_pii_masked_in_case_analysis(engine: Any) -> None:
    question = "Thủ tục ly hôn đơn phương gồm những bước nào? Gọi tôi 0912345678."  # out of scope: issue = question
    _, m = _answer(engine, question, None)
    assert "0912345678" not in str(m["case_analysis"]) and "0912345678" not in m["content"]


class _FactsLLM:
    """Valid facts with a free-text `thong_tin_con_thieu`, then an unusable IRAC draft -> fallback frame."""

    usage = {"model": "ollama:qwen3.5:4b", "in_tok": 0, "out_tok": 0, "lan_goi": []}

    def reset_usage(self) -> None:
        pass

    def generate(self, system: str, user: str, json_mode: bool = False, max_tokens: int = 800) -> str:
        if json_mode:
            return (
                '{"vai_tro": "ben_kiem_soat", "linh_vuc": "chung", "loai_du_lieu": "co_ban", "hanh_vi": [],'
                ' "dong_y": "khong_ro", "co_thu_tien": null, "su_kien": ["Ông Nam ở quận 3"], "cau_hoi_phap_ly": "",'
                ' "thong_tin_con_thieu": ["Ông Nam đã ký hợp đồng chưa?"]}'
            )
        return "không đúng định dạng"

    def describe(self) -> str:
        return "facts"


def test_llm_free_text_never_leaves_the_frame(engine: Any) -> None:
    """D25: the frame's follow-up questions come from the facts; LLM-written ones are dropped."""
    _, m = _answer(engine, case_question("C02"), _FactsLLM())
    assert m["case_analysis"]["is_fallback_frame"] and m["case_analysis"]["follow_up_questions"] == []
    assert "Ông Nam" not in str(m) and "Cần hỏi thêm" not in m["content"]

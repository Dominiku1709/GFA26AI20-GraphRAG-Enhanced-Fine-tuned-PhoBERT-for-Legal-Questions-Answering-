"""Mock engine for `QA_MODE=mock` (PRD 10.1): answers come from `contract/examples/assistant_message_*.json`.

Same calling shape as the real engine (PRD 8.3): `answer(question, *, generator, today, on_stage)`, plus the
mock scenario. Stage sequences follow `contract/examples/sse_*.txt`.
"""

import asyncio
import random
from datetime import date
from typing import Any

from app.services.engine_result import EngineAnswer, StageCallback
from app.services.examples import ContractExamples

ANSWER_SCENARIOS = ("answered", "fallback", "refused", "partial_refusal", "llm_unavailable")

_EXAMPLE = {
    "answered": "assistant_message_answered",
    "fallback": "assistant_message_fallback_debug",
    "refused": "assistant_message_refused",
    "partial_refusal": "assistant_message_partial_refusal",
    "llm_unavailable": "assistant_message_llm_unavailable",
    "extractive": "assistant_message_llm_unavailable",
    # case analysis (contract v2.2.0): real answers of the demo machine (C3.7)
    "case_answered": "assistant_message_case_answered",
    "case_fallback": "assistant_message_case_fallback",
    "case_out_of_scope": "assistant_message_case_out_of_scope",
}
CASE_SCENARIOS = ("case_answered", "case_fallback", "case_out_of_scope")
ATTACHMENT_SCENARIOS = ("attachment_ready", "attachment_warning", "attachment_failed")  # uploads, not answers

_RETRIEVAL = ["analyzing", "retrieving", "expanding_graph"]
_STAGES = {
    "answered": [*_RETRIEVAL, "generating", "verifying"],
    "refused": [*_RETRIEVAL, "generating", "verifying"],
    "partial_refusal": [*_RETRIEVAL, "generating", "verifying"],
    "fallback": [*_RETRIEVAL, "generating", "verifying", "regenerating", "verifying", "fallback"],
    "llm_unavailable": [*_RETRIEVAL, "generating", "fallback"],
    "extractive": _RETRIEVAL,
    "failed": ["analyzing", "retrieving"],
    "case_answered": ["analyzing", "extracting_facts", "retrieving", "generating", "verifying"],
    "case_fallback": ["analyzing", "extracting_facts", "retrieving", "fallback"],
    "case_out_of_scope": ["analyzing", "extracting_facts", "retrieving"],
}


class MockEngineError(RuntimeError):
    pass


class MockEngine:
    ready = True
    supports_case = True

    def __init__(
        self, examples: ContractExamples, delay_min: float, delay_max: float, rng: random.Random | None = None
    ) -> None:
        self._examples = examples
        self._delay = (delay_min, max(delay_min, delay_max))
        self._rng = rng or random.Random()

    def resolve(self, scenario: str, generator: str, mode: str = "lookup") -> str:
        """Concrete behaviour for a scenario: `random` picks an answer kind, `queued` answers normally.
        PRD 10.1: `case_*` only for `mode = case_analysis`; any other scenario there -> case_answered (case_fallback
        with `extractive`, which never calls the LLM). `failed` keeps failing in both modes."""
        if mode == "case_analysis":
            if scenario in CASE_SCENARIOS or scenario == "failed":
                return scenario
            return "case_fallback" if generator == "extractive" else "case_answered"
        if scenario in CASE_SCENARIOS or scenario in ATTACHMENT_SCENARIOS:
            scenario = "random"
        if scenario == "queued":
            return "answered"
        if scenario == "random":
            return "extractive" if generator == "extractive" else self._rng.choice(ANSWER_SCENARIOS)
        return scenario

    async def answer(
        self,
        question: str,
        *,
        generator: str,
        scenario: str,
        today: date,
        on_stage: StageCallback,
        mode: str = "lookup",
    ) -> EngineAnswer:
        kind = self.resolve(scenario, generator, mode)
        stages = _STAGES[kind]
        step = self._rng.uniform(*self._delay) / (len(stages) + 1)
        for stage in stages:
            on_stage(stage)
            await asyncio.sleep(step)
        if kind == "failed":
            raise MockEngineError("mock scenario 'failed'")
        await asyncio.sleep(step)
        return self._build(kind, question, today)

    def _build(self, kind: str, question: str, today: date) -> EngineAnswer:
        example: dict[str, Any] = self._examples.get(_EXAMPLE[kind])
        citations = example["citations"]
        usage = example["usage"]
        system_warnings = [] if kind == "extractive" else example["system_warnings"]
        debug = example["debug"] or _synthesized_debug(example)
        analysis = {
            **debug["analysis"],
            "normalized_question": question.strip(),
            "retrieval_query": question.strip(),
            "as_of": today.isoformat(),
        }
        if kind in CASE_SCENARIOS:
            return self._build_case(example, question, today)
        return EngineAnswer(
            status=example["status"],
            generator=example["generator"],
            content=example["content"],
            citations=citations,
            check=debug["check"],
            context=debug["context"],
            analysis=analysis,
            first_draft=debug["first_draft"],
            system_warnings=system_warnings,
            effective_note=example["effective_note"],
            partial_refusal=example["partial_refusal"],
            as_of=today,
            tries=debug["tries"],
            fallback=debug["fallback"],
            usage=usage,
            retrieval_ms=example["timings_ms"]["retrieval"],
        )

    def _build_case(self, example: dict[str, Any], question: str, today: date) -> EngineAnswer:
        """Case examples are exported with their debug block (PRD D32), so nothing is synthesized."""
        debug = example["debug"]
        analysis = {**debug["analysis"], "normalized_question": question.strip(), "retrieval_query": question.strip()}
        return EngineAnswer(
            status=example["status"],
            generator=example["generator"],
            content=example["content"],
            citations=example["citations"],
            check=None,
            context=debug["context"],
            analysis={**analysis, "as_of": today.isoformat()},
            first_draft=None,
            system_warnings=example["system_warnings"],
            effective_note=example["effective_note"],
            partial_refusal=False,
            as_of=today,
            tries=debug["tries"],
            fallback=debug["fallback"],
            usage=example["usage"],
            retrieval_ms=example["timings_ms"]["retrieval"],
            mode="case_analysis",
            case_analysis=example["case_analysis"],
        )


def _synthesized_debug(example: dict[str, Any]) -> dict[str, Any]:
    """Debug block consistent with an example that has none (only the fallback example ships a real one)."""
    citations = example["citations"]
    check = {
        "passed": True,
        "refused": example["status"] == "refused",
        "partial_refusal": example["partial_refusal"],
        "self_written_refusal": False,
        "errors": [],
        "warnings": [],
        "cited_ids": [c["id"] for c in citations],
    }
    llm_calls = example["usage"]["llm_calls"]
    return {
        "analysis": {
            "normalized_question": "",
            "retrieval_query": "",
            "question_type": "other",
            "document_hint": None,
            "explicit_refs": [],
            "entities": [],
            "as_of": example["as_of"],
            "no_diacritics": False,
        },
        "context": [
            {"id": c["id"], "location": c["location"], "source": c["source"], "reason": c["reason"], "text": c["text"]}
            for c in citations
        ],
        "check": check,
        "first_draft": {"content": example["content"], "check": check} if llm_calls else None,
        "tries": llm_calls,
        "fallback": example["status"] == "fallback",
    }

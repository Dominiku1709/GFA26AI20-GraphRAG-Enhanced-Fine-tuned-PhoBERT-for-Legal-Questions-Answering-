"""Real lookup engine for `QA_MODE=real` (PRD 5.2, 8.3): the frozen `LegalQA` behind the `AnswerEngine` interface.

* Loaded once, in a background thread, so the API answers `/health` (`engine: loading`) while PhoBERT loads.
* Each question runs in a worker thread; `on_stage` is handed back to the event loop with `call_soon_threadsafe`.
* Ollama down or failing: the same question is answered again with `generator="extractive"` and a system warning
  (`LLM_UNAVAILABLE` / `LLM_FAILED`). The engine itself is untouched.
* The engine output is translated to the contract vocabulary here (API_CONTRACT.md section 9).
"""

import asyncio
import logging
import os
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any

from app.core.config import Settings
from app.db.session import create_sync_engine
from app.services.engine_result import EngineAnswer, StageCallback

logger = logging.getLogger(__name__)

WARNING_MESSAGES = {
    "LLM_UNAVAILABLE": "Không kết nối được mô hình ngôn ngữ (Ollama). Đã chuyển sang chế độ trích nguyên văn.",
    "LLM_FAILED": "Mô hình ngôn ngữ gặp lỗi khi đang soạn câu trả lời. Đã chuyển sang chế độ trích nguyên văn.",
}
LLM_STAGES = frozenset({"generating", "regenerating"})

STATUS = {"tra_loi": "answered", "du_phong": "fallback", "tu_choi": "refused"}
IN_FORCE = {"con_hieu_luc": "in_force", "het_hieu_luc": "expired"}
SOURCE = {"tang1": "first_stage", "do_thi": "graph", "dinh_kem": "attached"}  # dinh_kem: case analysis only
DIRECTION = {
    "ra": "outgoing",
    "vao": "incoming",
    "ra_buoc2": "outgoing_2hop",
    "vao_buoc2": "incoming_2hop",
    "khai_niem": "concept",
    "uy_quyen": "delegation",
    "anh_em": "sibling",
}
QUESTION_TYPE = {
    "dinh_nghia": "definition",
    "dieu_kien": "condition",
    "thoi_han_con_so": "deadline_or_number",
    "che_tai": "penalty",
    "quyen_nghia_vu": "rights_obligations",
    "hanh_vi_cam": "prohibited_act",
    "hieu_luc": "effectiveness",
    "so_sanh": "comparison",
    "khac": "other",
}
ISSUE_MESSAGES = {
    "E1": "Mã căn cứ không tồn tại",
    "E2": "Mã không có trong ngữ cảnh",
    "E3": "Văn bản không có hiệu lực tại ngày áp dụng",
    "E4": "Con số không có trong đoạn được trích",
    "E5": "Phủ định bị đảo so với đoạn được trích",
    "E6": "Nội dung gần như không có trong đoạn được trích",
    "E7": "Chủ thể/cơ quan không có trong đoạn được trích",
    "E8": "Chế tài không có trong đoạn được trích",
    "W1": "Câu khẳng định không có trích dẫn",
    "W2": "Độ hỗ trợ từ vựng thấp",
    "W3": "Đoạn trích có ngoại lệ mà câu trả lời không nhắc",
    "W4": "Từ chối bằng câu tự viết thay vì câu chuẩn",
    "KL1": "Kết luận chắc chắn trong khi mọi dòng áp dụng đều chưa rõ",  # case analysis only
}


def export_llm_env(settings: Settings) -> None:
    """The frozen `llm_backends` reads its options from the environment; Settings stays the single source."""
    os.environ.update(
        OLLAMA_HOST=settings.ollama_base_url,
        OLLAMA_NUM_CTX=str(settings.ollama_num_ctx),
        OLLAMA_REQ_KEEP_ALIVE=settings.ollama_req_keep_alive,
        OLLAMA_TIMEOUT=str(settings.ollama_timeout),
        LLM_SEED=str(settings.llm_seed),
    )


def question_key(question: str, today: date) -> tuple[str, str]:
    """(normalized question, as_of) exactly as the engine's `analyze()` computes them; for the answer cache."""
    from app.engine.query_preprocess import as_of_date, expand_abbr
    from app.engine.text_norm import normalize_text

    normalized = expand_abbr(normalize_text(question))
    return normalized, as_of_date(normalized, today)


def llm_warning(exc: BaseException, last_stage: str | None) -> str | None:
    """Warning code when `exc` came from the LLM call, None when it did not (then it is a real failure)."""
    if last_stage not in LLM_STAGES:
        return None
    refused = isinstance(exc, urllib.error.URLError) and not isinstance(exc, urllib.error.HTTPError)
    return "LLM_UNAVAILABLE" if refused and last_stage == "generating" else "LLM_FAILED"


def _case_engine(qa: Any) -> Any:
    """PRD 8.7.4: the case engine only reads the loaded LegalQA."""
    from app.engine.case.case_pipeline import CaseEngine

    return CaseEngine(qa)


class LookupEngine:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._qa: Any = None
        self._case: Any = None  # CaseEngine over the same LegalQA (PRD 8.7.4)
        self._failed = False
        self._closers: list[Any] = []
        self._executor = ThreadPoolExecutor(max_workers=settings.qa_max_concurrency, thread_name_prefix="engine")

    @property
    def ready(self) -> bool:
        return self._qa is not None

    @property
    def supports_case(self) -> bool:
        return True

    @property
    def state(self) -> str:
        """`ComponentState` for /health."""
        return "up" if self.ready else "down" if self._failed else "loading"

    @property
    def passage_count(self) -> int | None:
        return len(self._qa.P) if self.ready else None

    async def load(self) -> None:
        try:
            qa = await asyncio.to_thread(self._build)
            self._case = await asyncio.to_thread(_case_engine, qa)
            self._qa = qa  # last: `ready` means both engines are there
            logger.info("Engine ready (graph_backend=%s)", self._settings.graph_backend)
        except Exception:
            self._failed = True
            logger.exception("Engine failed to load")

    def _build(self) -> Any:
        from app.engine.build_index import VectorIndex
        from app.engine.graph_api import Neo4jGraph, NxGraph
        from app.engine.pipeline import LegalQA, cau_hinh_phan_iv

        s = self._settings
        export_llm_env(s)
        if s.graph_backend == "neo4j":
            graph = Neo4jGraph(s.neo4j_uri, s.neo4j_user, s.neo4j_password.get_secret_value(), s.neo4j_database)
            self._closers.append(graph.close)
        else:
            graph = NxGraph()
        bind = create_sync_engine(s)
        self._closers.append(bind.dispose)
        config = {**cau_hinh_phan_iv(), "model": f"ollama:{s.llm_model}"}
        return LegalQA(config, graph=graph, vector_index=VectorIndex.load_pg(bind))

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
        for close in self._closers:
            close()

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
        loop = asyncio.get_running_loop()
        if mode == "case_analysis":
            return await loop.run_in_executor(
                self._executor,
                self._run_case,
                question,
                generator,
                today,
                lambda name: loop.call_soon_threadsafe(on_stage, name),
            )
        out, used, warning = await loop.run_in_executor(
            self._executor,
            self._run,
            question,
            generator,
            today,
            lambda name: loop.call_soon_threadsafe(on_stage, name),
        )
        return to_engine_answer(self._qa, out, used, warning)

    def _run_case(self, question: str, generator: str, today: date, on_stage: StageCallback) -> EngineAnswer:
        """Worker thread. One LLM object per question (usage is counted on it); `extractive` = rule-based frame.
        LLM failures do not raise: the case engine falls back to the frame and case_mapper adds the warning."""
        from app.engine.answer_gen import DISCLAIMER
        from app.engine.llm_backends import get_llm
        from app.services.case_mapper import to_case_answer

        llm = get_llm(self._qa.cfg["model"]) if generator == "llm" else None
        out = self._case.answer_case(question, llm=llm, today=today, on_stage=on_stage)
        return to_case_answer(self._qa, out, DISCLAIMER)

    def _run(self, question: str, generator: str, today: date, on_stage: StageCallback) -> tuple[dict, str, str | None]:
        """Worker thread. Returns (engine output, generator actually used, system warning code)."""
        last: list[str] = []

        def stage(name: str) -> None:
            last.append(name)
            on_stage(name)

        try:
            return self._qa.answer(question, generator=generator, today=today, on_stage=stage), generator, None
        except Exception as exc:
            warning = llm_warning(exc, last[-1] if last else None) if generator == "llm" else None
            if warning is None:
                raise
            logger.warning("LLM call failed (%s: %s); answering extractively", type(exc).__name__, exc)
            stage("fallback")
            return self._qa.answer(question, generator="extractive", today=today), "extractive", warning


# ---------------------------------------------------------------------- engine output -> contract (section 9)
def _reason(ly_do: dict[str, Any] | None) -> dict[str, Any] | None:
    if not ly_do:
        return None
    return {"seed": ly_do.get("hat_giong"), "direction": DIRECTION[ly_do["chieu"]], "via": ly_do.get("qua")}


def _issue(item: tuple[Any, ...]) -> dict[str, Any]:
    code, sentence_index, value = item[0], item[1], item[2]
    score = float(value) if code in ("E6", "W2") else None
    target = item[3] if code == "W1" else None if code in ("E6", "W2", "W4") else str(value)
    return {
        "code": code,
        "sentence_index": sentence_index,
        "target": target,
        "score": score,
        "message": ISSUE_MESSAGES[code],
    }


def map_check(check: dict[str, Any]) -> dict[str, Any]:
    return {
        "passed": check["dat"],
        "refused": check["tu_choi"],
        "partial_refusal": check["tu_choi_mot_phan"],
        "self_written_refusal": check["tu_choi_tu_viet"],
        "errors": [_issue(item) for item in check["loi"]],
        "warnings": [_issue(item) for item in check["canh_bao"]],
        "cited_ids": list(check["trich_dan"]),
    }


def _origin(citation: dict[str, Any], context: list[dict[str, Any]]) -> dict[str, Any]:
    """Context item a citation comes from. The check accepts citing the PARENT of a context passage (citation_check
    `in_context`), and then the engine leaves `nguon` empty: take the first context passage under it. The case branch
    also accepts a CHILD of a context passage (case_query.expand_ids): then take the passage above it."""
    if citation["nguon"] is not None:
        return citation
    cid = citation["id"]
    below = next((c for c in context if c["id"].startswith(cid + ".")), None)
    return below or next(c for c in context if cid.startswith(c["id"] + "."))


def map_citations(qa: Any, out: dict[str, Any]) -> list[dict[str, Any]]:
    """`out["citations"]` of either engine (same shape in pipeline.py and case_pipeline.py)."""
    return [
        {
            "id": c["id"],
            "location": c["vi_tri"],
            "document_id": c["id"].split(".")[0],
            "document_title": c["van_ban"],
            "document_short_title": qa.short.get(c["id"].split(".")[0], ""),
            "text": c["text"],
            "status": IN_FORCE[c["status"]],
            "effective_from": c["hieu_luc_tu"],
            "source": SOURCE[(origin := _origin(c, out["context"]))["nguon"]],
            "reason": _reason(origin["ly_do"]),
        }
        for c in out["citations"]
    ]


def map_context(qa: Any, context: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from app.engine.pipeline import vi_tri

    return [
        {
            "id": c["id"],
            "location": vi_tri(c["id"], qa.short),
            "source": SOURCE[c["nguon"]],
            "reason": _reason(c["ly_do"]),
            "text": qa.text[c["id"]],
        }
        for c in context
    ]


def map_analysis(info: dict[str, Any]) -> dict[str, Any]:
    return {
        "normalized_question": info["text_norm"],
        "retrieval_query": info["text_truy_hoi"],
        "question_type": QUESTION_TYPE[info["qtype"]],
        "document_hint": info["doc_hint"],
        "explicit_refs": list(info["refs"]),
        "entities": [{"label": e["label"], "text": e["text"], "canonical": e["canon"]} for e in info["entities"]],
        "as_of": info["as_of"],
        "no_diacritics": info["no_diacritics"],
    }


def to_engine_answer(qa: Any, out: dict[str, Any], generator: str, warning: str | None) -> EngineAnswer:
    usage = out["usage"]
    llm_calls = len(usage["lan_goi"])
    first = out["first"]
    return EngineAnswer(
        status=STATUS[out["trang_thai"]],
        generator=generator,
        content=out["answer"],
        citations=map_citations(qa, out),
        check=map_check(out["check"]),
        context=map_context(qa, out["context"]),
        analysis=map_analysis(out["analysis"]),
        first_draft={"content": first["answer"], "check": map_check(first["check"])} if llm_calls else None,
        system_warnings=[{"code": warning, "message": WARNING_MESSAGES[warning]}] if warning else [],
        effective_note=out["luu_y_hieu_luc"],
        partial_refusal=out["check"]["tu_choi_mot_phan"],
        as_of=date.fromisoformat(out["as_of"]),
        tries=out["tries"],
        fallback=out["fallback"],
        usage={
            "model": usage["model"],
            "prompt_tokens": usage["in_tok"],
            "completion_tokens": usage["out_tok"],
            "llm_calls": llm_calls,
        },
        retrieval_ms=out["ms"]["retrieval"],
    )

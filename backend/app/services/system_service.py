"""`/health` and `/meta`: contract examples in mock mode, real checks and hashes in real mode (S2 2.7)."""

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime
from typing import Any

import httpx
from neo4j import AsyncGraphDatabase
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import API_VERSION, APP_VERSION, Settings
from app.core.integrity import prompt_sha
from app.schemas.system import ComponentHealth, ComponentState, Health, Meta
from app.services.attachment_service import attachments_meta, doc_check_meta
from app.services.examples import ContractExamples
from app.services.lookup_engine import LookupEngine

CHECK_TIMEOUT_SECONDS = 3.0
CORPUS_CUTOFF_DATE = date(2026, 9, 13)  # corpus snapshot date, fixed by the contract (Meta.corpus.cutoff_date)
# v2.3.0 texts approved by the user on 2026-12-14 (same as contract/examples/meta.json)
ATTACHMENT_PRIVACY_NOTICE = (
    "Tệp chỉ được đọc thành chữ để kiểm tra các căn cứ được viện dẫn. Ảnh và tệp gốc không được lưu; phần chữ đã "
    "che thông tin cá nhân và tự xoá sau 24 giờ hoặc khi bạn xoá hội thoại. Vui lòng không gửi giấy tờ tùy thân."
)
DOC_CHECK_DISCLAIMER = "Hệ thống chỉ kiểm tra căn cứ được viện dẫn, không đánh giá tính hợp pháp của văn bản."


def _limits(s: Settings) -> dict[str, int]:
    return {
        "max_question_chars": s.max_question_chars,
        "questions_per_minute": s.questions_per_minute,
        "max_queue": s.qa_max_queue,
    }


class MockSystemService:
    def __init__(self, settings: Settings, examples: ContractExamples) -> None:
        self._settings = settings
        self._examples = examples

    async def health(self) -> Health:
        data = self._examples.get("health_mock")
        data["checked_at"] = datetime.now(UTC)
        return Health.model_validate(data)

    def meta(self) -> Meta:
        """Corpus figures, `prompt_sha` and `config_version` come from the contract example in mock mode."""
        s = self._settings
        data = self._examples.get("meta")
        data.update(
            app_version=APP_VERSION,
            api_version=API_VERSION,
            qa_mode=s.qa_mode,
            llm={"model": s.llm_model, "digest": s.llm_model_digest},
            dense_encoder=s.dense_model_name,
            graph_backend=s.graph_backend,
            limits=_limits(s),
            attachments=attachments_meta(s),
            doc_check=doc_check_meta(s),
        )
        if data["case_analysis"] is not None:  # D30: same switch as in real mode
            data["case_analysis"].update(
                enabled=s.case_analysis_enabled, default_eta_seconds=s.case_default_eta_seconds
            )
        return Meta.model_validate(data)


class SystemService:
    """Real mode. `down` when postgres, neo4j or the engine is not up; `degraded` when ollama or redis is down."""

    def __init__(
        self, settings: Settings, db: AsyncEngine, lookup: LookupEngine, config_version: str, case_version: str
    ) -> None:
        from app.engine.answer_gen import DISCLAIMER, PROMPT_VERSION, REFUSAL, SYSTEM
        from app.engine.case.case_facts import SYSTEM_FACTS
        from app.engine.case.irac import REFUSAL_CASE, SYSTEM_IRAC
        from app.engine.passages import build_passages, load_units

        self._settings = settings
        self._db = db
        self._lookup = lookup
        documents = json.loads((settings.data_dir / "corpus" / "documents.json").read_text(encoding="utf-8"))
        self._meta = Meta.model_validate(
            {
                "app_version": APP_VERSION,
                "api_version": API_VERSION,
                "qa_mode": settings.qa_mode,
                "llm": {"model": settings.llm_model, "digest": settings.llm_model_digest},
                "prompt_version": PROMPT_VERSION,
                "prompt_sha": prompt_sha(SYSTEM),
                "dense_encoder": settings.dense_model_name,
                "graph_backend": settings.graph_backend,
                "corpus": {
                    "cutoff_date": CORPUS_CUTOFF_DATE,
                    "document_count": len(documents),
                    "in_force_document_count": sum(d["status"] == "con_hieu_luc" for d in documents),
                    "passage_count": len(build_passages(load_units())),
                },
                "config_version": config_version,
                "limits": _limits(settings),
                "texts": {
                    "disclaimer": DISCLAIMER,
                    "refusal": REFUSAL,
                    "attachment_privacy_notice": ATTACHMENT_PRIVACY_NOTICE,
                    "doc_check_disclaimer": DOC_CHECK_DISCLAIMER,
                },
                "case_analysis": {  # D30: the branch is there; `enabled` follows CASE_ANALYSIS_ENABLED
                    "enabled": settings.case_analysis_enabled,
                    "experimental": True,
                    "prompt_sha_facts": prompt_sha(SYSTEM_FACTS),
                    "prompt_sha_irac": prompt_sha(SYSTEM_IRAC),
                    "config_version": case_version,
                    "default_eta_seconds": settings.case_default_eta_seconds,
                    "refusal": REFUSAL_CASE,
                },
                "attachments": attachments_meta(settings),
                "doc_check": doc_check_meta(settings),
            }
        )
        self._redis = Redis.from_url(settings.redis_url, socket_timeout=CHECK_TIMEOUT_SECONDS)
        self._neo4j = (
            AsyncGraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password.get_secret_value()),
                connection_timeout=CHECK_TIMEOUT_SECONDS,
            )
            if settings.graph_backend == "neo4j"
            else None
        )
        self._http = httpx.AsyncClient(base_url=settings.ollama_base_url, timeout=CHECK_TIMEOUT_SECONDS)

    def meta(self) -> Meta:
        return self._meta

    async def aclose(self) -> None:
        await self._redis.aclose()
        await self._http.aclose()
        if self._neo4j is not None:
            await self._neo4j.close()

    async def health(self) -> Health:
        postgres, neo4j, redis, ollama = await asyncio.gather(
            _probe(self._postgres),
            _probe(self._neo4j.verify_connectivity) if self._neo4j else _disabled(),
            _probe(self._redis.ping),
            _probe(self._ollama),
        )
        engine = ComponentHealth(state=ComponentState(self._lookup.state), latency_ms=None, detail=None)
        required = [postgres, engine] + ([neo4j] if self._neo4j else [])
        if any(c.state != ComponentState.up for c in required):
            status = "down"
        elif ComponentState.down in (redis.state, ollama.state):
            status = "degraded"
        else:
            status = "ok"
        return Health.model_validate(
            {
                "status": status,
                "components": {
                    "postgres": postgres,
                    "neo4j": neo4j,
                    "redis": redis,
                    "ollama": ollama,
                    "engine": engine,
                },
                "checked_at": datetime.now(UTC),
            }
        )

    async def _postgres(self) -> None:
        async with self._db.connect() as conn:
            await conn.execute(text("SELECT 1"))

    async def _ollama(self) -> str | None:
        """Up when the server answers and has the model; a detail when its digest is not the evaluated one."""
        response = await self._http.get("/api/tags")
        response.raise_for_status()
        models: list[dict[str, Any]] = response.json().get("models", [])
        model = next((m for m in models if m.get("name") == self._settings.llm_model), None)
        if model is None:
            raise LookupError(f"chưa có model {self._settings.llm_model}")
        digest = str(model.get("digest", ""))
        if not digest.startswith(self._settings.llm_model_digest):
            return f"digest {digest[:12]} khác {self._settings.llm_model_digest}"
        return None


async def _disabled() -> ComponentHealth:
    return ComponentHealth(state=ComponentState.disabled, latency_ms=None, detail=None)


async def _probe(check: Callable[[], Awaitable[Any]]) -> ComponentHealth:
    """Run one check with a timeout. Only the error type goes into `detail` (no URLs or credentials)."""
    started = time.perf_counter()
    try:
        result = await asyncio.wait_for(check(), CHECK_TIMEOUT_SECONDS)
    except Exception as exc:
        detail = str(exc) if isinstance(exc, LookupError) else type(exc).__name__
        return ComponentHealth(state=ComponentState.down, latency_ms=None, detail=detail)
    latency = round((time.perf_counter() - started) * 1000, 1)
    detail = result if isinstance(result, str) else None
    return ComponentHealth(state=ComponentState.up, latency_ms=latency, detail=detail)

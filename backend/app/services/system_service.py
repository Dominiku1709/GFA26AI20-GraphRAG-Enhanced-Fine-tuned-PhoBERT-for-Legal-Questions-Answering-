"""`/health` and `/meta` in mock mode. Real checks and integrity hashes are S2 (task 2.7)."""

from datetime import UTC, datetime

from app.core.config import API_VERSION, APP_VERSION, Settings
from app.schemas.system import Health, Meta
from app.services.examples import ContractExamples


class MockSystemService:
    def __init__(self, settings: Settings, examples: ContractExamples) -> None:
        self._settings = settings
        self._examples = examples

    def health(self) -> Health:
        data = self._examples.get("health_mock")
        data["checked_at"] = datetime.now(UTC)
        return Health.model_validate(data)

    def meta(self) -> Meta:
        """Corpus figures, `prompt_sha` and `config_version` come from `meta.json` until the engine is ported."""
        s = self._settings
        data = self._examples.get("meta")
        data.update(
            app_version=APP_VERSION,
            api_version=API_VERSION,
            qa_mode=s.qa_mode,
            llm={"model": s.llm_model, "digest": s.llm_model_digest},
            dense_encoder=s.dense_model_name,
            graph_backend=s.graph_backend,
            limits={
                "max_question_chars": s.max_question_chars,
                "questions_per_minute": s.questions_per_minute,
                "max_queue": s.qa_max_queue,
            },
        )
        return Meta.model_validate(data)

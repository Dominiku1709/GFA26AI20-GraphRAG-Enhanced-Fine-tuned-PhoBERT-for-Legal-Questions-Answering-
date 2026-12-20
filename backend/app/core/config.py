"""Application settings: the only place configuration is read (PRD 5.3, CLAUDE.md)."""

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent

APP_VERSION = "0.1.0"
API_VERSION = "2.3.0"  # contract/openapi.yaml info.version
API_PREFIX = "/api/v1"

MockScenarioName = Literal[
    "answered",
    "fallback",
    "refused",
    "partial_refusal",
    "llm_unavailable",
    "failed",
    "busy",
    "queued",
    "case_answered",
    "case_fallback",
    "case_out_of_scope",
    "attachment_ready",  # uploads only (DK1.6); answers treat them as `random`
    "attachment_warning",
    "attachment_failed",
    "random",
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_env: Literal["dev", "demo"] = "dev"
    qa_mode: Literal["mock", "real"] = "mock"
    frontend_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173", "http://localhost:3000"]
    log_level: str = "INFO"
    log_retention_until: date = date(2026, 12, 31)

    # --- Paths (relative paths are resolved against backend/) ---
    data_dir: Path = REPO_DIR / "data"
    artifacts_dir: Path = REPO_DIR / "artifacts"
    contract_dir: Path = REPO_DIR / "contract"
    dense_model_name: str = "F1-D2-s42"

    # Hosts are 127.0.0.1, not localhost: on Windows localhost tries ::1 first and compose binds 127.0.0.1 only,
    # which costs ~2 s per connection with asyncpg and ~130 s with psycopg.

    # --- PostgreSQL + pgvector ---
    postgres_user: str = "legalqa"
    postgres_password: SecretStr = SecretStr("change-me")
    postgres_db: str = "legalqa"
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432

    # --- Neo4j ---
    graph_backend: Literal["neo4j", "networkx"] = "neo4j"
    neo4j_uri: str = "bolt://127.0.0.1:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: SecretStr = SecretStr("change-me-too")
    neo4j_database: str = "neo4j"

    # --- Redis ---
    redis_url: str = "redis://127.0.0.1:6379/0"
    cache_ttl_seconds: int = 604800
    rate_limit_lookup: str = "10/minute"  # questions per user_id (PRD D29)
    rate_limit_case: str = "3/minute"  # case-analysis questions per user_id (PRD D29)

    # --- Ollama ---
    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen3.5:4b"
    llm_model_digest: str = "d8b0f5e9760c"
    llm_seed: int = 42
    ollama_num_ctx: int = 8192
    ollama_req_keep_alive: str = "30m"
    ollama_timeout: float = 600

    # --- Admin (PRD D16, 10.2) ---
    admin_accounts: str = ""
    admin_jwt_secret: SecretStr = SecretStr("change-me-long-random-string")
    admin_token_ttl_hours: int = 8
    admin_login_rate_limit: str = "5/minute"

    # --- Users (PRD D21, D29); secret must differ from ADMIN_JWT_SECRET ---
    user_jwt_secret: SecretStr = SecretStr("change-me-another-long-random-string")
    user_token_ttl_hours: int = 12
    user_token_ttl_remember_days: int = 30
    user_login_rate_limit: str = "5/minute"  # per username
    register_rate_limit: str = "5/minute"  # per client IP, counter only (never stored or logged)

    # --- QA queue ---
    qa_max_concurrency: int = 1
    qa_max_queue: int = 8
    qa_max_wait_seconds: float = 150  # PRD D28: estimated wait above this => 503 BUSY
    max_question_chars: int = 1000

    # --- Case analysis (PRD 8.7, D30): experimental, off unless switched on ---
    case_analysis_enabled: bool = False
    case_default_eta_seconds: int = Field(default=24, ge=1)  # median of 15 real case answers (C3.7)

    # --- Attachments (PRD appendix E, D38, D42): experimental, off unless switched on ---
    attachments_enabled: bool = False
    tesseract_cmd: str = ""  # path to tesseract(.exe); empty = find it on PATH
    attach_max_mb: int = Field(default=10, ge=1)
    attach_max_pages: int = Field(default=20, ge=1)  # longer PDFs: first pages only + TRUNCATED_PAGES (Q-DK6)
    attach_max_scan_pages: int = Field(default=5, ge=0)  # PDF pages without a text layer that are OCR-ed (Q-DK4)
    attach_max_per_conversation: int = Field(default=20, ge=1)
    attach_ttl_hours: int = Field(default=24, ge=1)
    ocr_max_parallel: int = Field(default=1, ge=1)
    ocr_warn_conf: float = Field(default=0.70, ge=0, le=1)  # LOW_CONFIDENCE below this page confidence (Q-DK1, DK4)
    rate_limit_upload: str = "10/minute"  # uploads per user_id
    doc_check_enabled: bool = False  # mode doc_check (D42); also needs ATTACHMENTS_ENABLED

    # --- SSE ---
    sse_ping_seconds: float = Field(default=15, gt=0)

    # --- Mock mode (PRD 10.1) ---
    mock_scenario: MockScenarioName = "random"
    mock_delay_min: float = Field(default=1.0, ge=0)
    mock_delay_max: float = Field(default=3.0, ge=0)

    @field_validator("frontend_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("data_dir", "artifacts_dir", "contract_dir")
    @classmethod
    def _resolve_path(cls, value: Path) -> Path:
        return value if value.is_absolute() else (BACKEND_DIR / value).resolve()

    @property
    def mock_scenarios_enabled(self) -> bool:
        """`X-Mock-Scenario` is honoured only in dev + mock (PRD 10.1)."""
        return self.app_env == "dev" and self.qa_mode == "mock"

    @property
    def questions_per_minute(self) -> int:
        return parse_rate(self.rate_limit_lookup)[0]


def parse_rate(spec: str) -> tuple[int, int]:
    """Parse `N/second|minute|hour` into (count, window seconds)."""
    windows = {"second": 1, "minute": 60, "hour": 3600}
    count, _, unit = spec.strip().partition("/")
    if not count.isdigit() or unit not in windows or int(count) < 1:
        raise ValueError(f"Invalid rate limit spec: {spec!r} (expected e.g. '10/minute')")
    return int(count), windows[unit]


@lru_cache
def get_settings() -> Settings:
    return Settings()

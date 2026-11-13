"""Builds the service graph once per app (in the lifespan): mock (PRD 10.1) or real (PostgreSQL + engine)."""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.core.errors import ErrorCode
from app.core.integrity import EXPECTED_CONFIG_VERSION, EXPECTED_PROMPT_SHA, config_version, prompt_sha
from app.db.session import create_engine, create_session_factory
from app.repositories import Repository
from app.repositories.memory import InMemoryRepository
from app.repositories.postgres import PostgresRepository
from app.services.admin_auth import AdminAuth, parse_admin_accounts
from app.services.conversation_service import ConversationService
from app.services.document_service import CorpusDocumentService, MockDocumentService
from app.services.examples import ContractExamples
from app.services.lookup_engine import LookupEngine
from app.services.mock_engine import MockEngine
from app.services.qa_service import MSG_PROCESSING_FAILED, AnswerEngine, QaService
from app.services.rate_limit import InMemoryRateLimiter
from app.services.stats_service import MockStatsService
from app.services.system_service import MockSystemService, SystemService
from app.services.user_auth import UserAuth

logger = logging.getLogger(__name__)


@dataclass
class Services:
    system: MockSystemService | SystemService
    documents: MockDocumentService | CorpusDocumentService
    conversations: ConversationService
    qa: QaService
    admin: AdminAuth
    users: UserAuth
    stats: MockStatsService
    # real mode only
    repo: Repository | None = None
    lookup: LookupEngine | None = None
    db: AsyncEngine | None = None
    _loading: asyncio.Task[None] | None = field(default=None, repr=False)

    async def start(self) -> None:
        if isinstance(self.repo, PostgresRepository):
            error = {"code": ErrorCode.INTERNAL.value, "message": MSG_PROCESSING_FAILED}
            if count := await self.repo.fail_pending(error):
                logger.warning("Marked %d answers left pending by the previous run as failed", count)
        await self.qa.start()
        if self.lookup is not None:
            self._loading = asyncio.create_task(self.lookup.load())

    async def aclose(self) -> None:
        await self.qa.aclose()
        if isinstance(self.system, SystemService):
            await self.system.aclose()
        if self._loading is not None:
            self._loading.cancel()
        if self.lookup is not None:
            self.lookup.close()
        if self.db is not None:
            await self.db.dispose()


def _admin(settings: Settings) -> AdminAuth:
    return AdminAuth(
        parse_admin_accounts(settings.admin_accounts),
        settings.admin_jwt_secret.get_secret_value(),
        settings.admin_token_ttl_hours,
        InMemoryRateLimiter(settings.admin_login_rate_limit),
    )


def _users(settings: Settings, repo: Repository) -> UserAuth:
    return UserAuth(
        repo,
        settings.user_jwt_secret.get_secret_value(),
        timedelta(hours=settings.user_token_ttl_hours),
        timedelta(days=settings.user_token_ttl_remember_days),
        InMemoryRateLimiter(settings.user_login_rate_limit),
        InMemoryRateLimiter(settings.register_rate_limit),
    )


def build_mock_services(settings: Settings) -> Services:
    examples = ContractExamples(settings.contract_dir)
    repo = InMemoryRepository()
    engine = MockEngine(examples, settings.mock_delay_min, settings.mock_delay_max)
    return Services(
        system=MockSystemService(settings, examples),
        documents=MockDocumentService(examples, settings.data_dir / "corpus" / "units.jsonl"),
        conversations=ConversationService(repo),
        qa=QaService(settings, repo, engine),
        admin=_admin(settings),
        users=_users(settings, repo),
        stats=MockStatsService(examples),
    )


def current_config_version(settings: Settings) -> str:
    """config_version of the files actually loaded; a mismatch means prompt or retrieval changed (contract 8.6)."""
    from app.engine.answer_gen import SYSTEM

    sha = prompt_sha(SYSTEM)
    version = config_version(settings.data_dir / "config" / "retrieval.json", sha, settings.llm_model_digest)
    if (sha, version) != (EXPECTED_PROMPT_SHA, EXPECTED_CONFIG_VERSION):
        logger.warning(
            "prompt_sha/config_version %s/%s differ from the evaluated %s/%s: prompt or retrieval settings changed",
            sha,
            version,
            EXPECTED_PROMPT_SHA,
            EXPECTED_CONFIG_VERSION,
        )
    return version


def build_real_services(settings: Settings) -> Services:
    examples = ContractExamples(settings.contract_dir)
    db = create_engine(settings)
    repo = PostgresRepository(create_session_factory(db))
    lookup = LookupEngine(settings)
    engine: AnswerEngine = lookup
    version = current_config_version(settings)
    return Services(
        system=SystemService(settings, db, lookup, version),
        documents=CorpusDocumentService(settings.data_dir / "corpus"),
        conversations=ConversationService(repo),
        qa=QaService(settings, repo, engine, version),
        admin=_admin(settings),
        users=_users(settings, repo),
        stats=MockStatsService(examples),
        repo=repo,
        lookup=lookup,
        db=db,
    )

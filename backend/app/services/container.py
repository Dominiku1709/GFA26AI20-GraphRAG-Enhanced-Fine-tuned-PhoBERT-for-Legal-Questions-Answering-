"""Builds the service graph once per app (in the lifespan): mock (PRD 10.1) or real (PostgreSQL + engine)."""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import timedelta

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.core.errors import ErrorCode
from app.core.integrity import (
    EXPECTED_CASE_CONFIG_VERSION,
    EXPECTED_CONFIG_VERSION,
    EXPECTED_PROMPT_SHA,
    case_config_version,
    config_version,
    prompt_sha,
)
from app.db.session import create_engine, create_session_factory
from app.repositories import Repository
from app.repositories.memory import InMemoryRepository
from app.repositories.postgres import PostgresRepository
from app.repositories.stats import StatsRepository
from app.services.admin_auth import AdminAuth, parse_admin_accounts
from app.services.attachment_service import MSG_FAILED as MSG_ATTACHMENT_FAILED
from app.services.attachment_service import AttachmentService, Reader, build_mock_reader, build_reader
from app.services.cache_service import AnswerCache
from app.services.conversation_service import ConversationService
from app.services.doc_check_service import DocCheckService
from app.services.document_service import CorpusDocumentService, MockDocumentService
from app.services.examples import ContractExamples
from app.services.lookup_engine import LookupEngine, question_key
from app.services.mock_engine import MockEngine
from app.services.qa_service import MSG_PROCESSING_FAILED, AnswerEngine, QaService
from app.services.rate_limit import InMemoryRateLimiter, RateLimiter, RedisRateLimiter
from app.services.small_talk import SmallTalk
from app.services.stats_service import MockStatsService, StatsService
from app.services.system_service import DOC_CHECK_DISCLAIMER, MockSystemService, SystemService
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
    stats: MockStatsService | StatsService
    attachments: AttachmentService
    # real mode only
    repo: Repository | None = None
    lookup: LookupEngine | None = None
    db: AsyncEngine | None = None
    redis: Redis | None = None
    _loading: asyncio.Task[None] | None = field(default=None, repr=False)

    async def start(self) -> None:
        if isinstance(self.repo, PostgresRepository):
            error = {"code": ErrorCode.INTERNAL.value, "message": MSG_PROCESSING_FAILED}
            if count := await self.repo.fail_pending(error):
                logger.warning("Marked %d answers left pending by the previous run as failed", count)
            error = {"code": ErrorCode.ATTACHMENT_FAILED.value, "message": MSG_ATTACHMENT_FAILED}
            if count := await self.repo.fail_processing_attachments(error):
                logger.warning("Marked %d attachments left processing by the previous run as failed", count)
        await self.qa.start()
        await self.attachments.start()
        if self.lookup is not None:
            self._loading = asyncio.create_task(self.lookup.load())

    async def aclose(self) -> None:
        await self.qa.aclose()
        await self.attachments.aclose()
        if isinstance(self.system, SystemService):
            await self.system.aclose()
        if self._loading is not None:
            self._loading.cancel()
        if self.lookup is not None:
            self.lookup.close()
        if self.db is not None:
            await self.db.dispose()
        if self.redis is not None:
            await self.redis.aclose()


@dataclass
class _Limiters:
    question: RateLimiter
    case_question: RateLimiter
    user_login: RateLimiter
    register: RateLimiter
    admin_login: RateLimiter
    upload: RateLimiter


def _in_memory_limiters(s: Settings) -> _Limiters:
    return _Limiters(
        InMemoryRateLimiter(s.rate_limit_lookup),
        InMemoryRateLimiter(s.rate_limit_case),
        InMemoryRateLimiter(s.user_login_rate_limit),
        InMemoryRateLimiter(s.register_rate_limit),
        InMemoryRateLimiter(s.admin_login_rate_limit),
        InMemoryRateLimiter(s.rate_limit_upload),
    )


def _redis_limiters(s: Settings, redis: Redis) -> _Limiters:
    """PRD 9.3 / D29: questions per user_id + mode, logins per username, sign-ups per (hashed) IP."""
    return _Limiters(
        RedisRateLimiter(redis, s.rate_limit_lookup, "question"),
        RedisRateLimiter(redis, s.rate_limit_case, "question"),  # keys carry the mode
        RedisRateLimiter(redis, s.user_login_rate_limit, "login"),
        RedisRateLimiter(redis, s.register_rate_limit, "register", hash_keys=True),
        RedisRateLimiter(redis, s.admin_login_rate_limit, "admin_login"),
        RedisRateLimiter(redis, s.rate_limit_upload, "upload"),
    )


def _admin(settings: Settings, limiters: _Limiters) -> AdminAuth:
    return AdminAuth(
        parse_admin_accounts(settings.admin_accounts),
        settings.admin_jwt_secret.get_secret_value(),
        settings.admin_token_ttl_hours,
        limiters.admin_login,
    )


def _users(settings: Settings, repo: Repository, limiters: _Limiters) -> UserAuth:
    return UserAuth(
        repo,
        settings.user_jwt_secret.get_secret_value(),
        timedelta(hours=settings.user_token_ttl_hours),
        timedelta(days=settings.user_token_ttl_remember_days),
        limiters.user_login,
        limiters.register,
    )


def _question_limiters(limiters: _Limiters) -> dict[str, RateLimiter]:
    return {"lookup": limiters.question, "case_analysis": limiters.case_question}


def _small_talk(documents: MockDocumentService | CorpusDocumentService, disclaimer: str) -> SmallTalk:
    return SmallTalk(sum(d.has_full_text for d in documents.list_documents().items), disclaimer)


def _law_numbers(documents: MockDocumentService | CorpusDocumentService) -> list[str]:
    return [d.number for d in documents.list_documents().items]  # for the LAW_TEXT warning


def _doc_check(settings: Settings, disclaimer: str) -> DocCheckService | None:
    """Rule-based on data/corpus, the same in mock and real mode (no model needed); None without a corpus."""
    corpus = settings.data_dir / "corpus"
    if not (corpus / "units.jsonl").is_file():
        return None
    return DocCheckService(corpus, DOC_CHECK_DISCLAIMER, disclaimer)


def _mock_reader(settings: Settings, examples: ContractExamples) -> Reader:
    return build_mock_reader(examples, settings.mock_delay_min, settings.mock_delay_max)


def build_mock_services(settings: Settings) -> Services:
    examples = ContractExamples(settings.contract_dir)
    repo = InMemoryRepository()
    engine = MockEngine(examples, settings.mock_delay_min, settings.mock_delay_max)
    limiters = _in_memory_limiters(settings)
    documents = MockDocumentService(examples, settings.data_dir / "corpus" / "units.jsonl")
    disclaimer = examples.get("meta")["texts"]["disclaimer"]
    small_talk = _small_talk(documents, disclaimer)
    attachments = AttachmentService(settings, repo, _mock_reader(settings, examples), limiters.upload)
    qa = QaService(
        settings,
        repo,
        engine,
        _question_limiters(limiters),
        small_talk,
        attachments=attachments,
        doc_check=_doc_check(settings, disclaimer),
    )
    return Services(
        system=MockSystemService(settings, examples),
        documents=documents,
        conversations=ConversationService(repo),
        qa=qa,
        admin=_admin(settings, limiters),
        users=_users(settings, repo, limiters),
        stats=MockStatsService(examples),
        attachments=attachments,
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


def current_case_config_version(lookup_version: str) -> str:
    """PRD 8.7.5: case_config_version of the prompts actually loaded; a mismatch is logged like config_version."""
    from app.engine.case.case_facts import SYSTEM_FACTS
    from app.engine.case.irac import SYSTEM_IRAC

    version = case_config_version(lookup_version, prompt_sha(SYSTEM_FACTS), prompt_sha(SYSTEM_IRAC))
    if version != EXPECTED_CASE_CONFIG_VERSION:
        logger.warning(
            "case_config_version %s differs from %s: case prompts changed", version, EXPECTED_CASE_CONFIG_VERSION
        )
    return version


def build_real_services(settings: Settings) -> Services:
    db = create_engine(settings)
    sessions = create_session_factory(db)
    repo = PostgresRepository(sessions)
    lookup = LookupEngine(settings)
    engine: AnswerEngine = lookup
    version = current_config_version(settings)
    # short timeouts: with Redis down a question should lose milliseconds, not seconds (PRD 9.3: run without cache)
    redis = Redis.from_url(settings.redis_url, socket_connect_timeout=0.5, socket_timeout=1)
    limiters = _redis_limiters(settings, redis)
    versions = {"lookup": version, "case_analysis": current_case_config_version(version)}
    cache = AnswerCache(redis, settings.cache_ttl_seconds, versions, question_key)
    from app.engine.answer_gen import DISCLAIMER

    documents = CorpusDocumentService(settings.data_dir / "corpus")
    small_talk = _small_talk(documents, DISCLAIMER)
    attachments = AttachmentService(settings, repo, build_reader(settings, _law_numbers(documents)), limiters.upload)
    qa = QaService(
        settings,
        repo,
        engine,
        _question_limiters(limiters),
        small_talk,
        versions,
        cache,
        attachments=attachments,
        doc_check=_doc_check(settings, DISCLAIMER),
    )
    return Services(
        system=SystemService(settings, db, lookup, version, versions["case_analysis"]),
        documents=documents,
        conversations=ConversationService(repo),
        qa=qa,
        admin=_admin(settings, limiters),
        users=_users(settings, repo, limiters),
        stats=StatsService(StatsRepository(sessions)),
        attachments=attachments,
        repo=repo,
        lookup=lookup,
        db=db,
        redis=redis,
    )

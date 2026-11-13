"""Builds the service graph once per app (in the lifespan)."""

from dataclasses import dataclass
from datetime import timedelta

from app.core.config import Settings
from app.repositories.memory import InMemoryRepository
from app.services.admin_auth import AdminAuth, parse_admin_accounts
from app.services.conversation_service import ConversationService
from app.services.document_service import MockDocumentService
from app.services.examples import ContractExamples
from app.services.mock_engine import MockEngine
from app.services.qa_service import QaService
from app.services.rate_limit import InMemoryRateLimiter
from app.services.stats_service import MockStatsService
from app.services.system_service import MockSystemService
from app.services.user_auth import UserAuth


@dataclass
class Services:
    system: MockSystemService
    documents: MockDocumentService
    conversations: ConversationService
    qa: QaService
    admin: AdminAuth
    users: UserAuth
    stats: MockStatsService

    async def start(self) -> None:
        await self.qa.start()

    async def aclose(self) -> None:
        await self.qa.aclose()


def build_mock_services(settings: Settings) -> Services:
    examples = ContractExamples(settings.contract_dir)
    repo = InMemoryRepository()
    engine = MockEngine(examples, settings.mock_delay_min, settings.mock_delay_max)
    admin = AdminAuth(
        parse_admin_accounts(settings.admin_accounts),
        settings.admin_jwt_secret.get_secret_value(),
        settings.admin_token_ttl_hours,
        InMemoryRateLimiter(settings.admin_login_rate_limit),
    )
    return Services(
        system=MockSystemService(settings, examples),
        documents=MockDocumentService(examples, settings.data_dir / "corpus" / "units.jsonl"),
        conversations=ConversationService(repo),
        qa=QaService(settings, repo, engine),
        admin=admin,
        users=UserAuth(
            repo,
            settings.user_jwt_secret.get_secret_value(),
            timedelta(hours=settings.user_token_ttl_hours),
            timedelta(days=settings.user_token_ttl_remember_days),
            InMemoryRateLimiter(settings.user_login_rate_limit),
            InMemoryRateLimiter(settings.register_rate_limit),
        ),
        stats=MockStatsService(examples),
    )

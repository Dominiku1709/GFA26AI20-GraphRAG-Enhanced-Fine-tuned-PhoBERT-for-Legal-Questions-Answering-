from typing import Annotated

from fastapi import Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.middleware import mock_scenario_var
from app.core.config import Settings
from app.schemas.admin import AdminMe
from app.schemas.auth import User
from app.services.container import Services

# Security scheme names match `components.securitySchemes` of the contract.
user_bearer = HTTPBearer(
    scheme_name="UserBearer",
    bearerFormat="JWT",
    description="User token from `/auth/register` or `/auth/login`. Signed with a different secret than admin tokens.",
    auto_error=False,
)
admin_bearer = HTTPBearer(scheme_name="AdminBearer", bearerFormat="JWT", auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_services(request: Request) -> Services:
    return request.app.state.services


async def get_current_user(
    services: Annotated[Services, Depends(get_services)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(user_bearer)],
) -> User:
    return await services.users.verify(credentials.credentials if credentials else None)


def get_admin(
    services: Annotated[Services, Depends(get_services)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(admin_bearer)],
) -> AdminMe:
    return services.admin.verify(credentials.credentials if credentials else None)


def get_mock_scenario(settings: Annotated[Settings, Depends(get_settings)]) -> str:
    """Scenario for the mock engine: `X-Mock-Scenario` (dev + mock only) > `MOCK_SCENARIO`."""
    header = mock_scenario_var.get() if settings.mock_scenarios_enabled else None
    return header or settings.mock_scenario


ServicesDep = Annotated[Services, Depends(get_services)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
AdminDep = Annotated[AdminMe, Depends(get_admin)]

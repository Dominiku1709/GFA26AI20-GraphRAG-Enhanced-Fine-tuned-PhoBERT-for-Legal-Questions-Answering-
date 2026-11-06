from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from app.api.middleware import mock_scenario_var
from app.core.config import Settings
from app.core.errors import ApiError, ErrorCode
from app.schemas.admin import AdminMe
from app.services.container import Services

MSG_CLIENT_ID_REQUIRED = "Thiếu hoặc sai định dạng X-Client-Id."

# Security scheme names match `components.securitySchemes` of the contract.
client_id_header = APIKeyHeader(
    name="X-Client-Id",
    scheme_name="ClientId",
    description="Anonymous client identifier, UUID v4 generated once by the frontend and kept in localStorage.",
    auto_error=False,
)
admin_bearer = HTTPBearer(scheme_name="AdminBearer", bearerFormat="JWT", auto_error=False)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_services(request: Request) -> Services:
    return request.app.state.services


def get_client_id(value: Annotated[str | None, Security(client_id_header)]) -> UUID:
    try:
        return UUID(value or "")
    except ValueError as exc:
        raise ApiError(ErrorCode.CLIENT_ID_REQUIRED, MSG_CLIENT_ID_REQUIRED, 400) from exc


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
ClientIdDep = Annotated[UUID, Depends(get_client_id)]
AdminDep = Annotated[AdminMe, Depends(get_admin)]

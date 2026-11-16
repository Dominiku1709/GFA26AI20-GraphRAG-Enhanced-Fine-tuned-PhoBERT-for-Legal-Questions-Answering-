from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.helpers import auth_headers, validate_response

API = "/api/v1"
ADMIN_USERNAME = "phuc"
ADMIN_PASSWORD = "mat-khau-thu-nghiem"
JWT_SECRET = "test-secret-at-least-32-bytes-long-xxxxxxxx"
USER_JWT_SECRET = "test-user-secret-at-least-32-bytes-long-yyyy"


@pytest.fixture(scope="session")
def admin_accounts() -> str:
    hasher = PasswordHasher()
    return f"{ADMIN_USERNAME}:{hasher.hash(ADMIN_PASSWORD)},other:{hasher.hash('khac')}"


@pytest.fixture
def make_settings(admin_accounts: str) -> Callable[..., Settings]:
    def make(**overrides: Any) -> Settings:
        values: dict[str, Any] = {
            "app_env": "dev",
            "qa_mode": "mock",
            "mock_scenario": "answered",
            "mock_delay_min": 0,
            "mock_delay_max": 0,
            "admin_accounts": admin_accounts,
            "admin_jwt_secret": JWT_SECRET,
            "user_jwt_secret": USER_JWT_SECRET,
            "frontend_origins": "http://localhost:5173",
            "rate_limit_lookup": "1000/minute",  # tests that need the real limit set it
        }
        values.update(overrides)
        return Settings(_env_file=None, **values)  # type: ignore[call-arg]

    return make


def _validate_hook(response: httpx.Response) -> None:
    response.read()
    validate_response(response, API)


@pytest.fixture
def make_client(make_settings: Callable[..., Settings]) -> Iterator[Callable[..., TestClient]]:
    """Clients validate every response against the contract unless `validate=False` (streams read lazily)."""
    clients: list[TestClient] = []

    def make(*, validate: bool = True, **overrides: Any) -> TestClient:
        client = TestClient(create_app(make_settings(**overrides)), raise_server_exceptions=False)
        if validate:
            client.event_hooks["response"].append(_validate_hook)
        client.__enter__()
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client()


@pytest.fixture
def headers(client: TestClient) -> dict[str, str]:
    return auth_headers(client)


@pytest.fixture
def conversation_id(client: TestClient, headers: dict[str, str]) -> str:
    response = client.post(f"{API}/conversations", json={"title": None}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]

"""User accounts (contract v2.0.0 section 7.1, rules 12-15)."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from tests.conftest import ADMIN_PASSWORD, ADMIN_USERNAME, API, USER_JWT_SECRET

PASSWORD = "mat-khau-123"


def register(client: TestClient, username: str, password: str = PASSWORD):  # noqa: ANN201
    return client.post(f"{API}/auth/register", json={"username": username, "password": password})


def login(client: TestClient, username: str, password: str = PASSWORD, **extra: object):  # noqa: ANN201
    return client.post(f"{API}/auth/login", json={"username": username, "password": password, **extra})


def hours_left(token: dict) -> float:
    expires_at = datetime.fromisoformat(token["expires_at"].replace("Z", "+00:00"))
    return (expires_at - datetime.now(UTC)).total_seconds() / 3600


def test_register_normalizes_and_logs_in(client: TestClient) -> None:
    response = register(client, "  Nguyen.Van_A  ")
    assert response.status_code == 201
    token = response.json()
    assert token["user"]["username"] == "nguyen.van_a"
    assert 30 * 24 - 1 < hours_left(token) <= 30 * 24  # as if `remember = true`
    me = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token['access_token']}"})
    assert me.json() == token["user"]


def test_username_taken_case_insensitive(client: TestClient) -> None:
    assert register(client, "phuc").status_code == 201
    taken = register(client, "PHUC")
    assert taken.status_code == 409
    assert taken.json()["error"]["code"] == "USERNAME_TAKEN"


@pytest.mark.parametrize(
    ("username", "password"),
    [("ab", PASSWORD), ("có-dấu", PASSWORD), ("a b c", PASSWORD), ("x" * 33, PASSWORD), ("hople", "ngan")],
)
def test_register_validation(client: TestClient, username: str, password: str) -> None:
    response = register(client, username, password)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_login_ttl_and_case(client: TestClient) -> None:
    register(client, "phuc")
    short = login(client, " Phuc ")
    assert short.status_code == 200
    assert 11.9 < hours_left(short.json()) <= 12
    assert 30 * 24 - 1 < hours_left(login(client, "phuc", remember=True).json()) <= 30 * 24


def test_login_failures_are_indistinguishable(client: TestClient) -> None:
    register(client, "phuc")
    wrong_password, unknown_user = login(client, "phuc", "sai-mat-khau"), login(client, "khongco")
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json()["error"]["code"] == unknown_user.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert wrong_password.json()["error"]["message"] == unknown_user.json()["error"]["message"]


def test_login_rate_limited_per_username(client: TestClient) -> None:
    register(client, "phuc")
    assert [login(client, "phuc", "sai").status_code for _ in range(5)] == [401] * 5
    blocked = login(client, "phuc")
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert 1 <= int(blocked.headers["Retry-After"]) <= 60
    assert login(client, "nguoikhac").status_code == 401  # other usernames are not blocked


def test_register_rate_limited_per_ip(client: TestClient) -> None:
    assert [register(client, f"user{i}").status_code for i in range(5)] == [201] * 5
    blocked = register(client, "user5")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_password_never_returned(client: TestClient) -> None:
    token = register(client, "phuc").json()
    assert "password" not in str(token) and "argon2" not in str(token)


def _user_token(sub: str, exp: datetime, secret: str = USER_JWT_SECRET, aud: str = "user") -> str:
    return jwt.encode({"sub": sub, "aud": aud, "exp": int(exp.timestamp())}, secret, algorithm="HS256")


@pytest.mark.parametrize(
    "auth",
    [
        None,
        "Bearer garbage",
        f"Bearer {_user_token(str(uuid4()), datetime.now(UTC) + timedelta(hours=1))}",  # unknown user
        f"Bearer {_user_token('not-a-uuid', datetime.now(UTC) + timedelta(hours=1))}",
        f"Bearer {_user_token(str(uuid4()), datetime.now(UTC) + timedelta(hours=1), aud='admin')}",
    ],
    ids=["missing", "garbage", "unknown-user", "bad-subject", "wrong-audience"],
)
def test_me_unauthorized(client: TestClient, auth: str | None) -> None:
    response = client.get(f"{API}/auth/me", headers={"Authorization": auth} if auth else {})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_expired_user_token(client: TestClient) -> None:
    user_id = register(client, "phuc").json()["user"]["id"]
    expired = _user_token(user_id, datetime.now(UTC) - timedelta(seconds=1))
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_tokens_do_not_cross_over(client: TestClient) -> None:
    user_token = register(client, "phuc").json()["access_token"]
    admin_token = client.post(
        f"{API}/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}
    ).json()["access_token"]
    assert client.get(f"{API}/admin/me", headers={"Authorization": f"Bearer {user_token}"}).status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 401
    assert client.get(f"{API}/conversations", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 401

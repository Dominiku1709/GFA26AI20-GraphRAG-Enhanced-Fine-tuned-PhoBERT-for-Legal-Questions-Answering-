from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from tests.conftest import ADMIN_PASSWORD, ADMIN_USERNAME, API, JWT_SECRET
from tests.helpers import example_json


def login(client: TestClient, username: str = ADMIN_USERNAME, password: str = ADMIN_PASSWORD) -> TestClient:
    return client.post(f"{API}/admin/login", json={"username": username, "password": password})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def token(client: TestClient) -> str:
    return login(client).json()["access_token"]


def test_login_and_me(client: TestClient) -> None:
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert (body["token_type"], body["username"]) == ("bearer", ADMIN_USERNAME)
    expires_at = datetime.fromisoformat(body["expires_at"])
    assert timedelta(hours=7, minutes=59) < expires_at - datetime.now(UTC) <= timedelta(hours=8)
    me = client.get(f"{API}/admin/me", headers=bearer(body["access_token"])).json()
    assert me == {"username": ADMIN_USERNAME, "expires_at": body["expires_at"]}


@pytest.mark.parametrize(
    ("username", "password"), [(ADMIN_USERNAME, "sai"), ("unknown", ADMIN_PASSWORD), ("other", ADMIN_PASSWORD)]
)
def test_wrong_credentials(client: TestClient, username: str, password: str) -> None:
    response = login(client, username, password)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_validation(client: TestClient) -> None:
    response = client.post(f"{API}/admin/login", json={"username": "", "password": "x"})
    assert response.status_code == 422


def test_login_rate_limited(client: TestClient) -> None:
    codes = [login(client, password="sai").status_code for _ in range(5)]
    assert codes == [401] * 5
    blocked = login(client)  # even the right password is refused inside the window
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert 1 <= int(blocked.headers["Retry-After"]) <= 60
    assert login(client, "other", "khac").status_code == 200  # limit is per username


def _token(sub: str, exp: datetime, secret: str = JWT_SECRET) -> str:
    return jwt.encode({"sub": sub, "aud": "admin", "exp": int(exp.timestamp())}, secret, algorithm="HS256")


@pytest.mark.parametrize(
    "auth",
    [
        None,
        "Bearer garbage",
        "Basic dXNlcjpwYXNz",
        f"Bearer {_token(ADMIN_USERNAME, datetime.now(UTC) - timedelta(seconds=1))}",
        f"Bearer {_token(ADMIN_USERNAME, datetime.now(UTC) + timedelta(hours=1), secret='wrong-secret-' * 3)}",
        f"Bearer {_token('removed-user', datetime.now(UTC) + timedelta(hours=1))}",
    ],
    ids=["missing", "garbage", "basic", "expired", "bad-signature", "unknown-user"],
)
def test_unauthorized(client: TestClient, auth: str | None) -> None:
    headers = {"Authorization": auth} if auth else {}
    for path in ("/admin/me", "/admin/feedback", "/admin/stats"):
        response = client.get(f"{API}{path}", headers=headers)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_admin_feedback(client: TestClient, token: str) -> None:
    body = client.get(f"{API}/admin/feedback", headers=bearer(token)).json()
    assert body == example_json("admin_feedback_page.json")
    assert len(client.get(f"{API}/admin/feedback", params={"score": -1}, headers=bearer(token)).json()["items"]) == 1
    assert client.get(f"{API}/admin/feedback", params={"score": 1}, headers=bearer(token)).json()["items"] == []
    response = client.get(f"{API}/admin/feedback", params={"score": 0}, headers=bearer(token))
    assert response.status_code == 422


def test_admin_stats(client: TestClient, token: str) -> None:
    body = client.get(f"{API}/admin/stats", headers=bearer(token)).json()
    today = datetime.now(UTC).date()  # the API's default period is in UTC, not the machine's local date
    assert body["period"] == {"from": (today - timedelta(days=30)).isoformat(), "to": today.isoformat()}
    expected = example_json("admin_stats.json")
    assert {k: v for k, v in body.items() if k != "period"} == {k: v for k, v in expected.items() if k != "period"}
    custom = client.get(
        f"{API}/admin/stats", params={"from": "2026-09-02", "to": "2026-10-01"}, headers=bearer(token)
    ).json()
    assert custom == expected


@pytest.mark.parametrize("params", [{"from": "2026-10-02", "to": "2026-10-01"}, {"from": "hôm qua"}])
def test_admin_stats_invalid(client: TestClient, token: str, params: dict[str, str]) -> None:
    response = client.get(f"{API}/admin/stats", params=params, headers=bearer(token))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

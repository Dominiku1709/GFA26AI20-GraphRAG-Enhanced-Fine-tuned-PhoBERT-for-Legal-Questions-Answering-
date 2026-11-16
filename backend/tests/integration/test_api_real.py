"""The API in `QA_MODE=real` on the real PostgreSQL, with a fake `LegalQA` (no model load). Every response is
validated against the contract. Users created here (`it.*`) are deleted afterwards (cascade)."""

import time
import urllib.error
import uuid
from collections.abc import Callable, Iterator
from typing import Any

import pytest
import redis
from fastapi.testclient import TestClient
from sqlalchemy import create_engine as create_blocking_engine
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import database_url
from app.services.lookup_engine import LookupEngine
from tests.conftest import ADMIN_PASSWORD, ADMIN_USERNAME, API
from tests.helpers import parse_sse
from tests.unit.test_lookup_engine import FakeQA

pytestmark = pytest.mark.integration

QUESTION = "Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu? Gọi tôi 0912345678"
SSE = {"Accept": "text/event-stream"}
TEST_REDIS_DB = 15  # cache + rate limit counters of these tests stay out of the dev database (0)


@pytest.fixture(scope="module", autouse=True)
def delete_test_users() -> Iterator[None]:
    yield
    engine = create_blocking_engine(database_url(get_settings(), "psycopg"))
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM users WHERE username LIKE 'it.%'"))
    engine.dispose()


@pytest.fixture
def real_client(make_client: Callable[..., TestClient], monkeypatch: pytest.MonkeyPatch) -> Callable[..., TestClient]:
    env = get_settings()
    db = {k: getattr(env, k) for k in ("postgres_user", "postgres_password", "postgres_db", "postgres_host")}
    redis_url = f"{env.redis_url.rsplit('/', 1)[0]}/{TEST_REDIS_DB}"
    with redis.Redis.from_url(redis_url) as r:
        r.flushdb()

    def make(qa: FakeQA | None = None, **overrides: Any) -> TestClient:
        monkeypatch.setattr(LookupEngine, "_build", lambda self: qa or FakeQA())
        overrides = {"redis_url": redis_url, **overrides}
        client = make_client(qa_mode="real", postgres_port=env.postgres_port, **db, **overrides)
        deadline = time.monotonic() + 10
        while client.app.state.services.lookup.state == "loading":  # type: ignore[attr-defined]
            assert time.monotonic() < deadline
            time.sleep(0.01)
        return client

    return make


def login(client: TestClient) -> dict[str, str]:
    username = f"it.{uuid.uuid4().hex[:10]}"
    response = client.post(f"{API}/auth/register", json={"username": username, "password": "mat-khau-123"})
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def new_conversation(client: TestClient, headers: dict[str, str]) -> str:
    return client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]


def test_question_history_feedback_and_ownership(real_client: Callable[..., TestClient]) -> None:
    client = real_client()
    alice, bob = login(client), login(client)
    conversation = new_conversation(client, alice)
    url = f"{API}/conversations/{conversation}/messages"

    answer = client.post(url, json={"content": QUESTION, "generator": "llm"}, headers=alice).json()
    assert (answer["state"], answer["status"], answer["generator"]) == ("completed", "answered", "llm")
    assert answer["usage"]["llm_calls"] == 2 and answer["debug"] is None

    history = client.get(url, headers=alice).json()["items"]
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[0]["content"].endswith("Gọi tôi [SĐT]")
    detail = client.get(f"{url}/{answer['id']}", params={"include_debug": True}, headers=alice).json()
    assert detail["debug"]["tries"] == 2 and detail["debug"]["first_draft"]["check"]["passed"] is False
    conversation_body = client.get(f"{API}/conversations/{conversation}", headers=alice).json()
    assert conversation_body["title"] == history[0]["content"][:60]
    assert conversation_body["message_count"] == 2

    feedback_url = f"{API}/messages/{answer['id']}/feedback"
    assert client.put(feedback_url, json={"score": 1, "note": "a@b.vn"}, headers=alice).json()["note"] == "[EMAIL]"
    for response in (
        client.get(f"{API}/conversations/{conversation}", headers=bob),
        client.get(url, headers=bob),
        client.get(f"{url}/{answer['id']}", headers=bob),
        client.put(feedback_url, json={"score": -1, "note": None}, headers=bob),
    ):
        assert response.status_code == 404

    assert client.delete(f"{API}/conversations/{conversation}", headers=alice).status_code == 204
    assert client.get(f"{API}/conversations/{conversation}", headers=alice).status_code == 404
    assert client.get(f"{API}/conversations", headers=alice).json()["items"] == []


def test_disconnect_then_recover(real_client: Callable[..., TestClient]) -> None:
    client = real_client(validate=False)
    headers = login(client)
    url = f"{API}/conversations/{new_conversation(client, headers)}/messages"
    with client.stream("POST", url, json={"content": QUESTION}, headers={**headers, **SSE}) as response:
        lines = response.iter_lines()
        created = parse_sse(f"{next(lines)}\n{next(lines)}\n\n")[0][1]
    message_url = f"{url}/{created['assistant_message_id']}"
    deadline = time.monotonic() + 10
    while (message := client.get(message_url, headers=headers).json())["state"] == "pending":
        assert time.monotonic() < deadline
        time.sleep(0.05)
    assert message["state"] == "completed"


def test_ollama_down_answers_extractively(real_client: Callable[..., TestClient]) -> None:
    qa = FakeQA(fail_with=urllib.error.URLError(ConnectionRefusedError(10061, "refused")))
    client = real_client(qa)
    headers = login(client)
    url = f"{API}/conversations/{new_conversation(client, headers)}/messages"
    frames = parse_sse(client.post(url, json={"content": QUESTION}, headers={**headers, **SSE}).text)
    stages = [data["stage"] for event, data in frames if event == "status"]
    assert stages[-2:] == ["generating", "fallback"]
    answer = frames[-2][1]
    assert (answer["generator"], answer["status"]) == ("extractive", "fallback")
    assert [w["code"] for w in answer["system_warnings"]] == ["LLM_UNAVAILABLE"]


def test_engine_failure_marks_message_failed(real_client: Callable[..., TestClient]) -> None:
    client = real_client(FakeQA(fail_with=RuntimeError("neo4j down"), fail_on="expanding_graph"))
    headers = login(client)
    url = f"{API}/conversations/{new_conversation(client, headers)}/messages"
    frames = parse_sse(client.post(url, json={"content": QUESTION}, headers={**headers, **SSE}).text)
    assert frames[-1][0] == "error" and frames[-1][1]["code"] == "INTERNAL"
    stored = client.get(f"{url}/{frames[-1][1]['assistant_message_id']}", headers=headers).json()
    assert (stored["state"], stored["error"]["code"]) == ("failed", "INTERNAL")


def test_health_meta_and_corpus(real_client: Callable[..., TestClient]) -> None:
    client = real_client()
    meta = client.get(f"{API}/meta").json()
    assert (meta["qa_mode"], meta["prompt_sha"], meta["config_version"]) == ("real", "b1907aa72cee", "b4c24a0975c8")
    assert meta["corpus"] == {
        "cutoff_date": "2026-09-13",
        "document_count": 16,
        "in_force_document_count": 12,
        "passage_count": 4056,
    }
    health = client.get(f"{API}/health").json()
    components = health["components"]
    assert {k: components[k]["state"] for k in ("postgres", "neo4j", "redis", "engine")} == dict.fromkeys(
        ("postgres", "neo4j", "redis", "engine"), "up"
    )
    assert health["status"] == ("ok" if components["ollama"]["state"] == "up" else "degraded")

    headers = login(client)
    assert len(client.get(f"{API}/documents", headers=headers).json()["items"]) == 16
    assert client.get(f"{API}/units/L116_2025.D1.K2", headers=headers).json()["text"].startswith("Luật này áp dụng")
    assert client.get(f"{API}/documents/ND332_2026/outline", headers=headers).status_code == 200


def test_networkx_backend_disables_neo4j_check(real_client: Callable[..., TestClient]) -> None:
    health = real_client(graph_backend="networkx").get(f"{API}/health").json()
    assert health["components"]["neo4j"] == {"state": "disabled", "latency_ms": None, "detail": None}


def test_repeated_question_is_served_from_cache(real_client: Callable[..., TestClient]) -> None:
    qa = FakeQA()
    client = real_client(qa)
    alice, bob = login(client), login(client)
    first_url = f"{API}/conversations/{new_conversation(client, alice)}/messages"
    first = client.post(first_url, json={"content": QUESTION, "generator": "llm"}, headers=alice).json()
    assert first["cache_hit"] is False and qa.calls == ["llm"]

    url = f"{API}/conversations/{new_conversation(client, bob)}/messages"
    frames = parse_sse(client.post(url, json={"content": QUESTION, "generator": "llm"}, headers={**bob, **SSE}).text)
    assert [event for event, _ in frames] == ["message.created", "answer", "done"]  # no queue, no engine stages
    hit = frames[1][1]
    assert qa.calls == ["llm"]
    assert hit["cache_hit"] is True and hit["timings_ms"]["total"] < 100
    assert hit["usage"]["llm_calls"] == 0 and hit["timings_ms"]["queue_wait"] == 0
    for field in ("content", "status", "generator", "citations"):
        assert hit[field] == first[field]
    detail = client.get(f"{url}/{hit['id']}", params={"include_debug": True}, headers=bob).json()
    assert detail["cache_hit"] is True and detail["debug"]["tries"] == 2

    other = client.post(url, json={"content": QUESTION, "generator": "extractive"}, headers=bob).json()
    assert other["cache_hit"] is False and qa.calls == ["llm", "extractive"]  # generator is part of the key
    reworded = client.post(url, json={"content": QUESTION + " ", "generator": "llm"}, headers=bob).json()
    assert reworded["cache_hit"] is False  # same normalized text, different raw question: the engine may differ


def test_redis_down_answers_without_cache(real_client: Callable[..., TestClient]) -> None:
    client = real_client(redis_url="redis://127.0.0.1:6390/0", rate_limit_lookup="2/minute")
    headers = login(client)  # login limiter falls back to the in-process counter
    url = f"{API}/conversations/{new_conversation(client, headers)}/messages"
    answers = [client.post(url, json={"content": QUESTION}, headers=headers) for _ in range(3)]
    first = answers[0].json()
    assert first["state"] == "completed" and first["cache_hit"] is False
    assert [w["code"] for w in first["system_warnings"]] == ["CACHE_UNAVAILABLE"]
    assert [a.status_code for a in answers] == [200, 200, 429]  # rate limit still enforced
    assert client.get(f"{API}/health").json()["components"]["redis"]["state"] == "down"


def test_rate_limits_use_redis(real_client: Callable[..., TestClient]) -> None:
    client = real_client(rate_limit_lookup="1/minute")
    headers = login(client)
    url = f"{API}/conversations/{new_conversation(client, headers)}/messages"
    assert client.post(url, json={"content": QUESTION}, headers=headers).status_code == 200
    again = real_client(rate_limit_lookup="1/minute")  # a second process sees the same counter
    limited = again.post(url, json={"content": QUESTION}, headers=headers)
    assert limited.status_code == 429 and limited.json()["error"]["code"] == "RATE_LIMITED"
    with redis.Redis.from_url(again.app.state.services.qa._settings.redis_url) as r:  # type: ignore[attr-defined]
        keys = {k.decode() for k in r.keys("rl:*")}
    assert any(k.startswith("rl:question:lookup:") for k in keys)
    assert not any("127.0.0.1" in k or "testclient" in k for k in keys)  # sign-up counter keys are hashed


def test_admin_pages_read_the_database(real_client: Callable[..., TestClient]) -> None:
    client = real_client()
    headers = login(client)
    url = f"{API}/conversations/{new_conversation(client, headers)}/messages"
    answer = client.post(url, json={"content": QUESTION}, headers=headers).json()
    client.put(f"{API}/messages/{answer['id']}/feedback", json={"score": -1, "note": "gọi 0912345678"}, headers=headers)

    token = client.post(f"{API}/admin/login", json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD}).json()
    admin = {"Authorization": f"Bearer {token['access_token']}"}
    feedback = client.get(f"{API}/admin/feedback", params={"score": -1}, headers=admin).json()["items"]
    mine = next(item for item in feedback if item["message_id"] == answer["id"])
    assert mine["note"] == "gọi [SĐT]" and mine["question"].endswith("Gọi tôi [SĐT]")
    assert "user_id" not in mine and "username" not in mine
    stats = client.get(f"{API}/admin/stats", headers=admin).json()
    assert stats["questions"]["total"] >= 1 and stats["feedback"]["down"] >= 1
    assert client.get(f"{API}/admin/stats", headers=headers).status_code == 401  # user token on an admin endpoint

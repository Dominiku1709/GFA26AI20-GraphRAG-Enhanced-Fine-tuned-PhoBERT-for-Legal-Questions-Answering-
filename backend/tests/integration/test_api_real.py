"""The API in `QA_MODE=real` on the real PostgreSQL, with a fake `LegalQA` (no model load). Every response is
validated against the contract. Users created here (`it.*`) are deleted afterwards (cascade)."""

import time
import urllib.error
import uuid
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine as create_blocking_engine
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import database_url
from app.services.lookup_engine import LookupEngine
from tests.conftest import API
from tests.helpers import parse_sse
from tests.unit.test_lookup_engine import FakeQA

pytestmark = pytest.mark.integration

QUESTION = "Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu? Gọi tôi 0912345678"
SSE = {"Accept": "text/event-stream"}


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

    def make(qa: FakeQA | None = None, **overrides: Any) -> TestClient:
        monkeypatch.setattr(LookupEngine, "_build", lambda self: qa or FakeQA())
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

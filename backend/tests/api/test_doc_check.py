"""`mode = doc_check` through the API (contract v2.3.0 rules 23, 25, 26; PRD E.5, D36, D41). The mock reader gives
every file the real OCR chunks of sample B1 (contract example attachment_text.json)."""

import asyncio
import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.services.conversation_service import utcnow
from tests.conftest import API
from tests.helpers import auth_headers, example_json, parse_sse

CONTENT = "Kiểm tra giúp tôi các căn cứ pháp luật được viện dẫn trong văn bản này."
PNG = {"file": ("quyet_dinh.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "image/png")}


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client(attachments_enabled=True, doc_check_enabled=True)


@pytest.fixture
def headers(client: TestClient) -> dict[str, str]:
    return auth_headers(client)


@pytest.fixture
def cid(client: TestClient, headers: dict[str, str]) -> str:
    return str(client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"])


def upload(client: TestClient, headers: dict[str, str], cid: str, *, scenario: str | None = None) -> str:
    extra = {"X-Mock-Scenario": scenario} if scenario else {}
    aid = str(client.post(f"{API}/conversations/{cid}/attachments", files=PNG, headers=headers | extra).json()["id"])
    for _ in range(100):
        if client.get(f"{API}/attachments/{aid}", headers=headers).json()["status"] != "processing":
            return aid
        time.sleep(0.02)
    raise AssertionError("still processing")


def check(client: TestClient, headers: dict[str, str], cid: str, ids: list[str], *, sse: bool = False) -> Any:
    accept = {"Accept": "text/event-stream"} if sse else {}
    body = {"content": CONTENT, "mode": "doc_check", "generator": "llm", "attachment_ids": ids}
    return client.post(f"{API}/conversations/{cid}/messages", json=body, headers=headers | accept)


def repo(client: TestClient) -> Any:
    return client.app.state.services.attachments._repo  # type: ignore[attr-defined]


def test_meta(client: TestClient) -> None:
    assert client.get(f"{API}/meta").json()["doc_check"] == {"enabled": True, "experimental": True}


def test_document_check_answer(client: TestClient, headers: dict[str, str], cid: str) -> None:
    aid = upload(client, headers, cid)
    response = check(client, headers, cid, [aid], sse=True)
    frames = parse_sse(response.text)
    assert [e for e, _ in frames] == ["message.created", "status", "answer", "done"]
    assert frames[1][1]["stage"] == "checking_references"
    answer = frames[2][1]
    # D36: no LLM whatever the request asked for; contract 5.7: no citations
    assert (answer["mode"], answer["status"], answer["generator"]) == ("doc_check", "answered", "extractive")
    assert answer["usage"] == {"model": "extractive", "prompt_tokens": 0, "completion_tokens": 0, "llm_calls": 0}
    assert (answer["citations"], answer["attachment_ids"], answer["cache_hit"]) == ([], [aid], False)
    result = answer["doc_check"]
    assert result["summary"]["total"] == 6 and result["summary"]["numbers_mismatch"] == 1
    assert {r["chunk_id"].split(".")[0] for r in result["references"]} == {"F1"}
    lines = answer["content"].splitlines()
    assert lines[0] == (
        "Đã kiểm tra 6 căn cứ được viện dẫn trong tệp: 4 hợp lệ, 1 hết hiệu lực, 1 không tồn tại, "
        "0 ngoài phạm vi dữ liệu."
    )
    assert "- Nghị định số 13/2023/NĐ-CP → hết hiệu lực [ND356_2025.D42.K2]" in lines
    assert "- khoản 9 Điều 53 Nghị định số 330/2026/NĐ-CP → không tồn tại [ND330_2026.D53]" in lines
    assert "Đối chiếu con số: 0 khớp, 1 không khớp." in lines
    meta = client.get(f"{API}/meta").json()["texts"]
    assert lines[-2:] == [meta["doc_check_disclaimer"], meta["disclaimer"]]
    # the stored message is the same answer; the question keeps its files too
    stored = client.get(f"{API}/conversations/{cid}/messages", headers=headers).json()["items"]
    assert stored[-1]["doc_check"] == result and stored[-1]["attachment_ids"] == [aid]


def test_no_reference_is_refused(
    client: TestClient, headers: dict[str, str], cid: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    aid = upload(client, headers, cid)
    chunks = repo(client)._chunks[next(iter(repo(client)._chunks))]
    for chunk in chunks:
        chunk.text = "Thông báo nghỉ lễ của công ty."
    answer = check(client, headers, cid, [aid]).json()
    assert answer["status"] == "refused"
    assert answer["content"].splitlines()[0] == "Không tìm thấy căn cứ được viện dẫn trong tệp."
    assert answer["doc_check"]["references"] == [] and answer["doc_check"]["summary"]["total"] == 0


def test_two_files(client: TestClient, headers: dict[str, str], cid: str) -> None:
    first, second = upload(client, headers, cid), upload(client, headers, cid)
    result = check(client, headers, cid, [first, second]).json()["doc_check"]
    assert {r["chunk_id"].split(".")[0] for r in result["references"]} == {"F1", "F2"}
    assert result["summary"]["total"] == 12  # the same phrases, but from two files


def _error(response: Any, status: int, example: str) -> None:
    assert response.status_code == status
    error, expected = response.json()["error"], example_json(example)["error"]
    assert (error["code"], error["message"]) == (expected["code"], expected["message"])


def test_file_checks_before_the_stream(client: TestClient, headers: dict[str, str], cid: str) -> None:
    """Contract rule 23: checked before the stream opens and before anything is stored."""
    _error(check(client, headers, cid, [], sse=True), 422, "error_attachment_required.json")
    _error(
        check(client, headers, cid, [upload(client, headers, cid, scenario="attachment_failed")]),
        422,
        "error_attachment_failed.json",
    )
    ready = upload(client, headers, cid)
    record = repo(client)._attachments[next(a for a in repo(client)._attachments if str(a) == ready)]
    record.status = "processing"
    _error(check(client, headers, cid, [ready]), 409, "error_attachment_not_ready.json")
    record.status = "ready"
    record.expires_at = utcnow() - timedelta(seconds=1)
    _error(check(client, headers, cid, [ready]), 410, "error_attachment_expired.json")
    assert check(client, headers, cid, [str(uuid4())]).status_code == 404
    other = str(client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"])
    record.expires_at = utcnow() + timedelta(hours=1)
    assert check(client, headers, other, [ready]).status_code == 404  # a file of another conversation
    assert check(client, auth_headers(client, "nguoi_khac"), cid, [ready]).status_code == 404
    assert client.get(f"{API}/conversations/{cid}/messages", headers=headers).json()["items"] == []


def test_shares_the_lookup_rate_limit(make_client: Callable[..., TestClient]) -> None:
    """Contract rule 26: a doc_check question counts as a lookup question."""
    client = make_client(attachments_enabled=True, doc_check_enabled=True, rate_limit_lookup="1/minute")
    headers = auth_headers(client)
    cid = str(client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"])
    aid = upload(client, headers, cid)
    assert check(client, headers, cid, [aid]).status_code == 200
    asked = client.post(
        f"{API}/conversations/{cid}/messages", json={"content": "Dữ liệu cá nhân là gì?"}, headers=headers
    )
    assert asked.status_code == 429


@pytest.mark.parametrize("mode", ["lookup", "case_analysis"])
def test_questions_without_files_reach_the_engine_unchanged(make_client: Callable[..., TestClient], mode: str) -> None:
    """D35 / E.10 regression: with both switches on, a question without files gives the engine exactly what it got
    before DK2 (the engine, lookup_engine and the prompt are unchanged, so the Ollama body is the same)."""
    client = make_client(attachments_enabled=True, doc_check_enabled=True, case_analysis_enabled=True)
    qa = client.app.state.services.qa  # type: ignore[attr-defined]
    engine, calls = qa._engine, []

    async def answer(question: str, **kwargs: Any) -> Any:
        calls.append((question, kwargs))
        return await original(question, **kwargs)

    original = engine.answer
    engine.answer = answer
    headers = auth_headers(client)
    cid = str(client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"])
    question = "Dữ liệu cá nhân nhạy cảm gồm những gì?"
    body = {"content": question, "mode": mode, "generator": "llm", "attachment_ids": []}
    assert client.post(f"{API}/conversations/{cid}/messages", json=body, headers=headers).status_code == 200
    [(sent, kwargs)] = calls
    assert sent == question
    assert (kwargs["generator"], kwargs["mode"]) == ("llm", mode)


def test_restart_after_a_document_check(client: TestClient, headers: dict[str, str], cid: str) -> None:
    """Startup seeds the queue ETA from stored answers; a doc_check answer (no queue) must not break it."""
    assert check(client, headers, cid, [upload(client, headers, cid)]).status_code == 200
    asyncio.run(client.app.state.services.qa.start())  # type: ignore[attr-defined]

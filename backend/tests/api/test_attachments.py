"""Attachment endpoints #23-#28 (contract v2.3.0, PRD appendix E.7.1, E.10 api). No Tesseract: either the mock
reader (DK1.6), or the real pipeline with `extract` returning a fixed page (warnings, chunks, masking are real)."""

import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.attachments import reader
from app.attachments.extract import ExtractError, Extraction, PageText, Paragraph
from app.services.attachment_service import attachments_meta
from app.services.conversation_service import utcnow
from tests.conftest import API
from tests.helpers import auth_headers, example_json, real_reader

AID = str(uuid4())
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
PNG = {"file": ("CCCD 001203004567.png", PNG_BYTES, "image/png")}
TEXT = "Căn cứ khoản 2 Điều 9 Nghị định 13/2023/NĐ-CP, gọi 0912345678 để được hỗ trợ trong 72 giờ."


@pytest.fixture
def page_text(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Make every file read as one page with the given text."""

    def set_text(text: str) -> None:
        extraction = Extraction([PageText(1, 0.95, [Paragraph(text, 0.95)])], 1)
        monkeypatch.setattr(reader, "extract", lambda *a, **k: extraction)

    set_text(TEXT)
    return set_text


@pytest.fixture
def on(make_client: Callable[..., TestClient], page_text: Callable[[str], None]) -> TestClient:
    return real_reader(make_client(attachments_enabled=True))


def _conversation(client: TestClient, headers: dict[str, str]) -> str:
    return client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]


def _upload(client: TestClient, headers: dict[str, str], cid: str, files: dict[str, Any] = PNG) -> Any:
    return client.post(f"{API}/conversations/{cid}/attachments", files=files, headers=headers)


def _wait(client: TestClient, headers: dict[str, str], aid: str) -> dict[str, Any]:
    for _ in range(100):
        body = client.get(f"{API}/attachments/{aid}", headers=headers).json()
        if body["status"] != "processing":
            return body
        time.sleep(0.02)
    raise AssertionError("still processing")


def _repo(client: TestClient) -> Any:
    return client.app.state.services.attachments._repo  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("method", "path", "kwargs"),
    [
        ("post", "/conversations/{cid}/attachments", {"files": PNG}),
        ("get", "/conversations/{cid}/attachments", {}),
        ("get", f"/attachments/{AID}", {}),
        ("delete", f"/attachments/{AID}", {}),
        ("get", f"/attachments/{AID}/text", {}),
        ("patch", f"/attachments/{AID}/text", {"json": {"chunk_id": "F1.P1.C1", "text": "Điều 7"}}),
    ],
)
def test_switched_off(
    client: TestClient, headers: dict[str, str], conversation_id: str, method: str, path: str, kwargs: dict
) -> None:
    """ATTACHMENTS_ENABLED=false (default, D42): every endpoint 409, before any other check."""
    url = API + path.format(cid=conversation_id)
    response = client.request(method, url, headers=headers, **kwargs)
    assert response.status_code == 409 and response.json()["error"]["code"] == "MODE_UNAVAILABLE"
    assert client.request(method, url, **kwargs).status_code == 401


def test_meta_follows_the_switch(client: TestClient, on: TestClient) -> None:
    off, enabled = client.get(f"{API}/meta").json()["attachments"], on.get(f"{API}/meta").json()["attachments"]
    assert (off["enabled"], enabled["enabled"]) == (False, True)
    assert enabled == {
        "enabled": True,
        "experimental": True,
        "max_per_message": 5,
        "max_per_conversation": 20,
        "max_mb": 10,
        "max_pages": 20,
        "media_types": ["image/jpeg", "image/png", "application/pdf"],
        "ttl_hours": 24,
        "warn_confidence": 0.7,
    }
    assert client.get(f"{API}/meta").json()["doc_check"] == {"enabled": False, "experimental": True}


def test_upload_read_and_text(on: TestClient) -> None:
    headers = auth_headers(on)
    cid = _conversation(on, headers)
    response = _upload(on, headers, cid)
    assert response.status_code == 202
    accepted = response.json()
    assert (accepted["status"], accepted["index"], accepted["pages"]) == ("processing", 1, None)
    assert accepted["filename"] == "CCCD [SỐ GIẤY TỜ].png"  # file names are masked too
    assert accepted["media_type"] == "image/png" and accepted["size_bytes"] == len(PNG_BYTES)

    ready = _wait(on, headers, accepted["id"])
    assert (ready["status"], ready["pages"], ready["confidence"], ready["warnings"]) == ("ready", 1, 0.95, [])
    assert ready["error"] is None

    text = on.get(f"{API}/attachments/{accepted['id']}/text", headers=headers).json()
    [page] = text["pages"]
    [chunk] = page["chunks"]
    assert (page["page"], page["confidence"], chunk["chunk_id"], chunk["edited"]) == (1, 0.95, "F1.P1.C1", False)
    assert "0912345678" not in chunk["text"] and "[SĐT]" in chunk["text"]
    assert "13/2023/NĐ-CP" in chunk["text"]

    second = _upload(on, headers, cid).json()
    _wait(on, headers, second["id"])
    items = on.get(f"{API}/conversations/{cid}/attachments", headers=headers).json()["items"]
    assert [i["index"] for i in items] == [1, 2]


def test_edit_a_chunk(on: TestClient) -> None:
    headers = auth_headers(on)
    aid = _upload(on, headers, _conversation(on, headers)).json()["id"]
    _wait(on, headers, aid)
    url = f"{API}/attachments/{aid}/text"
    edited = on.patch(url, json={"chunk_id": "F1.P1.C1", "text": "Điều 10, email a@b.vn"}, headers=headers).json()
    chunk = edited["pages"][0]["chunks"][0]
    assert (chunk["text"], chunk["edited"]) == ("Điều 10, email [EMAIL]", True)  # masked again
    unknown = on.patch(url, json={"chunk_id": "F1.P9.C1", "text": "x"}, headers=headers)
    assert unknown.status_code == 422 and unknown.json()["error"]["code"] == "VALIDATION_ERROR"
    bad_id = on.patch(url, json={"chunk_id": "P1", "text": "x"}, headers=headers)
    assert bad_id.status_code == 422


def test_warnings_and_failures(
    on: TestClient, page_text: Callable[[str], None], monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = auth_headers(on)
    cid = _conversation(on, headers)
    page_text("CĂN CƯỚC CÔNG DÂN\nSố: 001203004567\nHọ và tên: NGUYỄN VĂN A")
    warned = _wait(on, headers, _upload(on, headers, cid).json()["id"])
    assert warned["status"] == "ready"
    assert [(w["code"], w["page"]) for w in warned["warnings"]] == [("ID_DOCUMENT", 1)]

    page_text("  ")
    empty = _wait(on, headers, _upload(on, headers, cid).json()["id"])
    assert empty["status"] == "failed" and [w["code"] for w in empty["warnings"]] == ["NO_TEXT"]
    assert empty["error"] == {
        "code": "ATTACHMENT_FAILED",
        "message": example_json("error_attachment_failed.json")["error"]["message"],
    }

    def broken(*args: Any, **kwargs: Any) -> Extraction:
        raise ExtractError("cannot decode image")

    monkeypatch.setattr(reader, "extract", broken)
    failed = _wait(on, headers, _upload(on, headers, cid).json()["id"])
    assert (failed["status"], failed["error"]["code"], failed["pages"]) == ("failed", "ATTACHMENT_FAILED", None)


@pytest.mark.parametrize(
    ("files", "status", "code"),
    [
        ({"file": ("a.png", b"GIF89a....", "image/png")}, 415, "ATTACHMENT_TYPE"),  # content, not name / header
        ({"file": ("a.docx", b"PK\x03\x04....", "application/pdf")}, 415, "ATTACHMENT_TYPE"),
        ({"other": ("a.png", PNG_BYTES, "image/png")}, 422, "VALIDATION_ERROR"),
    ],
)
def test_upload_refused(on: TestClient, files: dict[str, Any], status: int, code: str) -> None:
    headers = auth_headers(on)
    response = _upload(on, headers, _conversation(on, headers), files)
    assert response.status_code == status and response.json()["error"]["code"] == code


def test_limits(make_client: Callable[..., TestClient], page_text: Callable[[str], None]) -> None:
    client = make_client(attachments_enabled=True, attach_max_mb=1, attach_max_per_conversation=1)
    headers = auth_headers(client)
    cid = _conversation(client, headers)
    big = {"file": ("a.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * (1024 * 1024), "image/png")}
    too_big = _upload(client, headers, cid, big)
    assert too_big.status_code == 422
    assert too_big.json()["error"]["details"] == {"limit": 1, "kind": "size_mb"}
    huge = {"file": ("a.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * (2 * 1024 * 1024), "image/png")}
    assert _upload(client, headers, cid, huge).json()["error"]["details"]["kind"] == "size_mb"  # Content-Length

    assert _upload(client, headers, cid).status_code == 202
    second = _upload(client, headers, cid)
    assert second.status_code == 422
    assert second.json()["error"]["details"] == {"limit": 1, "kind": "per_conversation"}


def test_upload_rate_limit(make_client: Callable[..., TestClient], page_text: Callable[[str], None]) -> None:
    client = make_client(attachments_enabled=True, rate_limit_upload="1/minute")
    headers = auth_headers(client)
    cid = _conversation(client, headers)
    assert _upload(client, headers, cid).status_code == 202
    limited = _upload(client, headers, cid)
    assert limited.status_code == 429 and int(limited.headers["Retry-After"]) >= 1


def test_ownership_expiry_and_delete(on: TestClient) -> None:
    owner, other = auth_headers(on), auth_headers(on, "nguoi_khac")
    cid = _conversation(on, owner)
    aid = _upload(on, owner, cid).json()["id"]
    _wait(on, owner, aid)
    for method, path in [("get", ""), ("get", "/text"), ("delete", "")]:
        assert on.request(method, f"{API}/attachments/{aid}{path}", headers=other).status_code == 404
    assert _upload(on, other, cid).status_code == 404
    assert on.get(f"{API}/conversations/{cid}/attachments", headers=other).status_code == 404

    record = _repo(on)._attachments[next(iter(_repo(on)._attachments))]
    record.expires_at = utcnow() - timedelta(seconds=1)
    expired = on.get(f"{API}/attachments/{aid}", headers=owner)
    assert expired.status_code == 410
    assert expired.json()["error"]["message"] == example_json("error_attachment_expired.json")["error"]["message"]
    assert on.get(f"{API}/conversations/{cid}/attachments", headers=owner).json()["items"] == []

    record.expires_at = utcnow() + timedelta(hours=1)
    assert on.delete(f"{API}/attachments/{aid}", headers=owner).status_code == 204
    assert on.get(f"{API}/attachments/{aid}", headers=owner).status_code == 404


def test_deleting_the_conversation_deletes_its_files(on: TestClient) -> None:
    headers = auth_headers(on)
    cid = _conversation(on, headers)
    aid = _upload(on, headers, cid).json()["id"]
    _wait(on, headers, aid)
    assert on.delete(f"{API}/conversations/{cid}", headers=headers).status_code == 204
    assert on.get(f"{API}/attachments/{aid}", headers=headers).status_code == 404
    assert _repo(on)._chunks == {}


async def test_sweep_deletes_expired_files() -> None:
    from app.repositories.memory import InMemoryRepository
    from app.repositories.records import AttachmentRecord

    repo = InMemoryRepository()
    now = utcnow()
    for hours in (-1, 1):
        record = AttachmentRecord(
            uuid4(), uuid4(), uuid4(), 0, "a", "image/png", 1, "x", now, now + timedelta(hours=hours)
        )
        await repo.add_attachment(record, 20)
    assert await repo.delete_expired_attachments(now) == 1
    assert len(repo._attachments) == 1


def test_meta_limits_example_shape() -> None:
    from app.core.config import Settings

    assert attachments_meta(Settings(_env_file=None))["enabled"] is False  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("scenario", "example"),
    [
        (None, "attachment_ready"),
        ("attachment_warning", "attachment_warning"),
        ("attachment_failed", "attachment_failed"),
    ],
)
def test_mock_scenarios(make_client: Callable[..., TestClient], scenario: str | None, example: str) -> None:
    """DK1.6: mock mode answers from the real-run examples, chosen by X-Mock-Scenario; no Tesseract."""
    client = make_client(attachments_enabled=True)
    headers = auth_headers(client)
    cid = _conversation(client, headers)
    _upload(client, headers, cid)  # a first file, so the mock result is file 2
    _wait(
        client, headers, client.get(f"{API}/conversations/{cid}/attachments", headers=headers).json()["items"][0]["id"]
    )
    upload_headers = headers | ({"X-Mock-Scenario": scenario} if scenario else {})
    aid = _upload(client, upload_headers, cid).json()["id"]
    body = _wait(client, headers, aid)
    expected = example_json(f"{example}.json")
    fields = ("status", "pages", "confidence", "warnings", "error")
    assert {k: body[k] for k in fields} == {k: expected[k] for k in fields}
    assert body["index"] == 2
    chunks = [
        c for p in client.get(f"{API}/attachments/{aid}/text", headers=headers).json()["pages"] for c in p["chunks"]
    ]
    if example == "attachment_failed":
        assert chunks == []
    else:
        texts = [c["text"] for p in example_json("attachment_text.json")["pages"] for c in p["chunks"]]
        assert [c["text"] for c in chunks] == texts
        assert {c["chunk_id"].split(".")[0] for c in chunks} == {"F2"}


def test_answer_scenarios_ignore_attachment_ones(make_client: Callable[..., TestClient]) -> None:
    from app.services.mock_engine import ATTACHMENT_SCENARIOS, MockEngine

    engine = MockEngine(None, 0, 0)  # type: ignore[arg-type]
    for scenario in ATTACHMENT_SCENARIOS:
        assert engine.resolve(scenario, "llm") in (
            "answered",
            "fallback",
            "refused",
            "partial_refusal",
            "llm_unavailable",
        )
        assert engine.resolve(scenario, "llm", "case_analysis") == "case_answered"

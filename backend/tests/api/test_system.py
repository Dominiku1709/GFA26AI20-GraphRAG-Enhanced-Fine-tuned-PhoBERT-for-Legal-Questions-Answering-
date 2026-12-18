import io
import json
import logging
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.core.logging import JsonFormatter, _RequestIdFilter
from tests.conftest import API
from tests.helpers import contract_spec, example_json


def test_health_mock(client: TestClient) -> None:
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["components"]["engine"] == {"state": "up", "latency_ms": None, "detail": "mock"}
    assert {c["state"] for name, c in body["components"].items() if name != "engine"} == {"disabled"}


def test_request_id_generated_and_echoed(client: TestClient) -> None:
    generated = client.get(f"{API}/health").headers["X-Request-Id"]
    assert generated.startswith("req-")
    assert client.get(f"{API}/health", headers={"X-Request-Id": "abc-123"}).headers["X-Request-Id"] == "abc-123"
    unsafe = client.get(f"{API}/health", headers={"X-Request-Id": "bad id\twith spaces"}).headers["X-Request-Id"]
    assert unsafe.startswith("req-")


def test_meta(make_client: Callable[..., TestClient]) -> None:
    body = make_client(rate_limit_lookup="10/minute").get(f"{API}/meta").json()
    assert body["qa_mode"] == "mock"
    assert body["api_version"] == contract_spec()["info"]["version"]  # X1 left it at 2.0.0
    assert body["prompt_sha"] == "b1907aa72cee"
    assert body["config_version"] == "b4c24a0975c8"
    assert body["limits"] == {"max_question_chars": 1000, "questions_per_minute": 10, "max_queue": 8}
    assert body["texts"] == example_json("meta.json")["texts"]
    assert body["attachments"]["enabled"] is False  # built in DK1, off by default (D42)
    assert body["doc_check"] == {"enabled": False, "experimental": True}  # built in DK2, off by default (D42)


def test_real_mode_texts_match_example() -> None:
    """The two v2.3.0 texts of real mode are the ones approved in contract/examples/meta.json."""
    from app.services.system_service import ATTACHMENT_PRIVACY_NOTICE, DOC_CHECK_DISCLAIMER

    texts = example_json("meta.json")["texts"]
    assert texts["attachment_privacy_notice"] == ATTACHMENT_PRIVACY_NOTICE
    assert texts["doc_check_disclaimer"] == DOC_CHECK_DISCLAIMER


def test_documents(client: TestClient, headers: dict[str, str]) -> None:
    body = client.get(f"{API}/documents", headers=headers).json()
    assert body == example_json("documents.json")


def test_outline_matches_contract_example(client: TestClient, headers: dict[str, str]) -> None:
    body = client.get(f"{API}/documents/ND332_2026/outline", headers=headers).json()
    assert body == example_json("document_outline.json")  # built from the corpus when it is present


@pytest.mark.parametrize("doc_id", ["L24_2018", "KHONG_CO"])  # no full text / unknown
def test_outline_not_found(client: TestClient, headers: dict[str, str], doc_id: str) -> None:
    response = client.get(f"{API}/documents/{doc_id}/outline", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_outline_requires_token(client: TestClient) -> None:
    assert client.get(f"{API}/documents/ND332_2026/outline").status_code == 401


def test_unit_from_example(client: TestClient, headers: dict[str, str]) -> None:
    assert client.get(f"{API}/units/ND332_2026.D9.K5", headers=headers).json() == example_json("unit.json")


def test_unit_from_citation(client: TestClient, headers: dict[str, str]) -> None:
    body = client.get(f"{API}/units/L116_2025.D7.K2.Pg", headers=headers).json()
    assert (body["level"], body["number"], body["parent_id"]) == ("point", "g", "L116_2025.D7.K2")


def test_unit_from_corpus(client: TestClient, headers: dict[str, str]) -> None:
    """Mock serves every corpus unit, not just the examples: outline articles and reason ids open (FS7 issue 1)."""
    for unit_id in ("ND332_2026.D9", "ND332_2026.D12.K4"):
        body = client.get(f"{API}/units/{unit_id}", headers=headers).json()
        assert body["id"] == unit_id and body["text"]


def test_unit_not_found(client: TestClient, headers: dict[str, str]) -> None:
    for unit_id in ("L91_2025.D999", "bad id!"):
        response = client.get(f"{API}/units/{unit_id}", headers=headers)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"


def test_unknown_route_and_method_are_error_responses(client: TestClient) -> None:
    missing = client.get(f"{API}/nope")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"
    wrong_method = client.put(f"{API}/health")
    assert wrong_method.status_code == 405
    assert wrong_method.json()["error"]["request_id"] == wrong_method.headers["X-Request-Id"]


def test_unhandled_error_is_internal(make_client: Callable[..., TestClient]) -> None:
    client = make_client()

    async def boom() -> None:
        raise RuntimeError("boom")

    client.app.add_api_route(f"{API}/boom", boom)  # type: ignore[attr-defined]
    response = client.get(f"{API}/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL"
    assert response.json()["error"]["request_id"] == response.headers["X-Request-Id"]


def test_cors(client: TestClient) -> None:
    preflight = client.options(
        f"{API}/conversations",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type, X-Mock-Scenario",
        },
    )
    assert preflight.status_code == 200
    allowed = preflight.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed and "x-mock-scenario" in allowed
    response = client.get(f"{API}/health", headers={"Origin": "http://localhost:5173"})
    exposed = response.headers["access-control-expose-headers"].lower()
    assert "x-request-id" in exposed and "retry-after" in exposed


def test_cors_demo_does_not_allow_mock_header(make_client: Callable[..., TestClient]) -> None:
    client = make_client(app_env="demo")
    preflight = client.options(
        f"{API}/conversations",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-Mock-Scenario",
        },
    )
    assert preflight.status_code == 400


def test_mock_header_not_in_openapi(client: TestClient) -> None:
    assert "X-Mock-Scenario" not in client.get("/openapi.json").text


def test_docs_page(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200


def test_dev_tools_off_in_demo(make_client: Callable[..., TestClient]) -> None:
    client = make_client(app_env="demo", validate=False)
    assert [client.get(path).status_code for path in ("/docs", "/redoc", "/openapi.json")] == [404, 404, 404]


def test_logs_are_json_with_request_id_and_no_client_address(client: TestClient) -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(_RequestIdFilter())
    app_logger = logging.getLogger("app")
    app_logger.addHandler(handler)
    try:
        client.get(f"{API}/health", params={"q": "bí mật"}, headers={"X-Request-Id": "req-log-test"})
    finally:
        app_logger.removeHandler(handler)
    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    access = [line for line in lines if line["logger"] == "app.api.middleware"][-1]
    assert access["msg"].startswith("GET /api/v1/health 200 ")
    assert access["request_id"] == "req-log-test" and access["level"] == "INFO"
    assert "bí mật" not in stream.getvalue() and "testclient" not in stream.getvalue()  # no query, no client host

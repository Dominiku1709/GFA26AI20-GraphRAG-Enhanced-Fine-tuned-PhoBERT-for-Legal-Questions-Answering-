import time
from collections.abc import Callable
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.conftest import API
from tests.helpers import assert_matches, auth_headers, event_shape, example_json, example_sse, parse_sse

QUESTION = "Nộp xong bộ hồ sơ xin giấy phép bán sản phẩm an ninh mạng thì chờ bao lâu Bộ Công an trả lời?"
SSE = {"Accept": "text/event-stream"}
# Fields that depend on the request (ids, clock) and are not compared with the examples.
VOLATILE = {"id", "conversation_id", "reply_to", "created_at", "completed_at", "timings_ms", "as_of"}


def ask(
    client: TestClient,
    conversation_id: str,
    headers: dict[str, str],
    *,
    sse: bool = False,
    scenario: str | None = None,
    **body: Any,
) -> Any:
    extra = {**(SSE if sse else {}), **({"X-Mock-Scenario": scenario} if scenario else {})}
    return client.post(
        f"{API}/conversations/{conversation_id}/messages",
        json={"content": QUESTION, **body},
        headers={**headers, **extra},
    )


def stable(message: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in message.items() if k not in VOLATILE}


def test_json_mode_answered(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    response = ask(client, conversation_id, headers)
    assert response.status_code == 200
    body = response.json()
    assert stable(body) == stable(example_json("assistant_message_answered.json"))
    conversation = client.get(f"{API}/conversations/{conversation_id}", headers=headers).json()
    assert conversation["title"] == QUESTION[:60]
    assert conversation["message_count"] == 2
    assert conversation["last_message_at"] == body["completed_at"]


def test_sse_answered(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    response = ask(client, conversation_id, headers, sse=True)
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-accel-buffering"] == "no"
    frames = parse_sse(response.text)
    expected = [s for s in event_shape(example_sse("sse_answered.txt")) if s != "status:queued"]
    assert event_shape(frames) == expected
    created, answer, done = frames[0][1], frames[-2][1], frames[-1][1]
    assert created["user_message"]["content"] == QUESTION
    assert created["assistant_message_id"] == answer["id"] == done["assistant_message_id"]
    assert answer["reply_to"] == created["user_message"]["id"]
    assert done["timings_ms"] == answer["timings_ms"]


def test_sse_frames_are_single_line_json(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    for block in ask(client, conversation_id, headers, sse=True).text.split("\n\n"):
        if block.strip():
            lines = block.split("\n")
            assert [line.split(": ", 1)[0] for line in lines] == ["event", "data"]


def test_sse_queued_matches_example(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    frames = parse_sse(ask(client, conversation_id, headers, sse=True, scenario="queued").text)
    assert event_shape(frames) == event_shape(example_sse("sse_answered.txt"))
    queued = [data for event, data in frames if event == "status" and data["stage"] == "queued"]
    # No completed answer yet => 15 s per position (contract 8.9).
    assert [(q["queue_position"], q["eta_seconds"]) for q in queued] == [(2, 30), (1, 15)]
    others = [data for event, data in frames if event == "status" and data["stage"] != "queued"]
    assert all(s["queue_position"] is None and s["eta_seconds"] is None for s in others)


def test_sse_fallback_matches_example(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    frames = parse_sse(ask(client, conversation_id, headers, sse=True, scenario="fallback").text)
    example = example_sse("sse_fallback.txt")
    assert event_shape(frames) == event_shape(example)
    assert stable(frames[-2][1]) == stable(example[-2][1])


def test_sse_error_matches_example(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    frames = parse_sse(ask(client, conversation_id, headers, sse=True, scenario="failed").text)
    example = example_sse("sse_error.txt")
    assert event_shape(frames) == event_shape(example)
    error = frames[-1][1]
    assert {k: error[k] for k in ("code", "message")} == {k: example[-1][1][k] for k in ("code", "message")}
    stored = client.get(
        f"{API}/conversations/{conversation_id}/messages/{error['assistant_message_id']}", headers=headers
    ).json()
    assert stable(stored) == stable(example_json("assistant_message_failed.json"))


@pytest.mark.parametrize(
    ("scenario", "example"),
    [
        ("answered", "assistant_message_answered.json"),
        ("fallback", "assistant_message_fallback_debug.json"),
        ("refused", "assistant_message_refused.json"),
        ("partial_refusal", "assistant_message_partial_refusal.json"),
        ("llm_unavailable", "assistant_message_llm_unavailable.json"),
    ],
)
def test_answer_scenarios(
    client: TestClient, headers: dict[str, str], conversation_id: str, scenario: str, example: str
) -> None:
    body = ask(client, conversation_id, headers, scenario=scenario).json()
    expected = stable(example_json(example))
    expected["debug"] = None
    assert stable(body) == expected


def test_failed_in_json_mode(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    body = ask(client, conversation_id, headers, scenario="failed").json()
    assert (body["state"], body["error"]["code"]) == ("failed", "INTERNAL")


def test_busy(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    for sse in (False, True):
        response = ask(client, conversation_id, headers, sse=sse, scenario="busy")
        assert response.status_code == 503
        assert response.headers["content-type"].startswith("application/json")
        assert int(response.headers["Retry-After"]) >= 1
        error = response.json()["error"]
        assert (error["code"], error["details"]) == ("BUSY", {"queue_size": 8, "eta_seconds": 120})  # 8 x 15 s
    assert client.get(f"{API}/conversations/{conversation_id}/messages", headers=headers).json()["items"] == []


def test_scenario_from_settings(make_client: Callable[..., TestClient]) -> None:
    client = make_client(mock_scenario="refused")
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    assert ask(client, conversation_id, headers).json()["status"] == "refused"


def test_scenario_header_ignored_in_demo(make_client: Callable[..., TestClient]) -> None:
    client = make_client(app_env="demo")
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    assert ask(client, conversation_id, headers, scenario="refused").json()["status"] == "answered"


def test_unknown_scenario_header_ignored(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    assert ask(client, conversation_id, headers, scenario="nonsense").json()["status"] == "answered"


def test_random_scenario(make_client: Callable[..., TestClient]) -> None:
    client = make_client(mock_scenario="random")
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    statuses = {ask(client, conversation_id, headers).json()["status"] for _ in range(12)}
    assert statuses <= {"answered", "fallback", "refused"}
    extractive = ask(client, conversation_id, headers, generator="extractive").json()
    assert (extractive["generator"], extractive["status"], extractive["system_warnings"]) == (
        "extractive",
        "fallback",
        [],
    )
    assert extractive["usage"]["llm_calls"] == 0


@pytest.mark.parametrize(
    ("content", "code"),
    [("", "INPUT_EMPTY"), ("   \n\t ", "INPUT_EMPTY"), ("x" * 1001, "INPUT_TOO_LONG")],
)
def test_input_errors(
    client: TestClient, headers: dict[str, str], conversation_id: str, content: str, code: str
) -> None:
    response = ask(client, conversation_id, headers, sse=True, content=content)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == code
    if code == "INPUT_TOO_LONG":
        assert error["details"] == {"length": 1001, "max": 1000}


def test_validation_error_details(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    response = ask(client, conversation_id, headers, generator="gpt")
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["fields"][0]["loc"] == ["body", "generator"]


@pytest.mark.parametrize("raw", [b'{"content": "Th\xe1i"}', b'{"content": ', b"not json"])
def test_unreadable_body(client: TestClient, headers: dict[str, str], conversation_id: str, raw: bytes) -> None:
    response = client.post(
        f"{API}/conversations/{conversation_id}/messages",
        content=raw,
        headers={**headers, "Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_case_analysis_switched_off(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    """D30: CASE_ANALYSIS_ENABLED=false (default) -> 409 MODE_UNAVAILABLE; lookup unchanged."""
    body, url = example_json("send_message_request_case.json"), f"{API}/conversations/{conversation_id}/messages"
    response = client.post(url, json=body, headers=headers)
    assert response.status_code == 409 and response.json()["error"]["code"] == "MODE_UNAVAILABLE"
    assert client.get(f"{API}/meta").json()["case_analysis"]["enabled"] is False
    answer = client.post(url, json={**body, "mode": "lookup"}, headers=headers)
    assert answer.json()["mode"] == "lookup" and answer.json()["case_analysis"] is None


@pytest.fixture
def case_client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client(case_analysis_enabled=True)


@pytest.mark.parametrize("switches", [{}, {"attachments_enabled": True}, {"doc_check_enabled": True}])
def test_doc_check_switched_off(make_client: Callable[..., TestClient], switches: dict[str, bool]) -> None:
    """D42: `doc_check` needs DOC_CHECK_ENABLED and ATTACHMENTS_ENABLED, else 409 before anything is stored."""
    client = make_client(**switches)
    headers = auth_headers(client)
    cid = client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]
    body = example_json("send_message_request_doc_check.json")
    response = client.post(f"{API}/conversations/{cid}/messages", json=body, headers=headers)
    assert response.status_code == 409 and response.json()["error"]["code"] == "MODE_UNAVAILABLE"
    assert client.get(f"{API}/conversations/{cid}/messages", headers=headers).json()["items"] == []
    assert client.get(f"{API}/meta").json()["doc_check"] == {"enabled": False, "experimental": True}


@pytest.mark.parametrize("mode", ["lookup", "case_analysis"])
def test_attachments_not_allowed(case_client: TestClient, mode: str) -> None:
    """D37: only `doc_check` takes attachments -> 422 ATTACHMENT_NOT_ALLOWED before the stream and before storing."""
    headers = auth_headers(case_client)
    cid = case_client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]
    response = ask(case_client, cid, headers, sse=True, mode=mode, attachment_ids=[str(uuid4())])
    assert response.status_code == 422
    error, expected = response.json()["error"], example_json("error_attachment_not_allowed.json")["error"]
    assert (error["code"], error["message"]) == (expected["code"], expected["message"])
    assert case_client.get(f"{API}/conversations/{cid}/messages", headers=headers).json()["items"] == []


def test_empty_attachment_ids_is_the_old_request(
    client: TestClient, headers: dict[str, str], conversation_id: str
) -> None:
    """Contract 8.22: `attachment_ids: []` behaves as v2.2.0; answers carry `attachment_ids: []`, `doc_check: null`."""
    answer = ask(client, conversation_id, headers, attachment_ids=[]).json()
    assert stable(answer) == stable(example_json("assistant_message_answered.json"))
    assert (answer["attachment_ids"], answer["doc_check"]) == ([], None)


def test_too_many_attachment_ids(make_client: Callable[..., TestClient]) -> None:
    """Contract rule 23: more than 5 files -> 422 ATTACHMENT_LIMIT `per_message` (example error_attachment_limit)."""
    client = make_client(attachments_enabled=True, doc_check_enabled=True)
    headers = auth_headers(client)
    cid = client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]
    response = ask(client, cid, headers, mode="doc_check", attachment_ids=[str(uuid4()) for _ in range(6)])
    assert response.status_code == 422
    error, expected = response.json()["error"], example_json("error_attachment_limit.json")["error"]
    assert {k: error[k] for k in ("code", "message", "details")} == {
        k: expected[k] for k in ("code", "message", "details")
    }


@pytest.mark.parametrize(
    ("scenario", "generator", "example", "stages"),
    [
        (None, "llm", "assistant_message_case_answered.json", ["generating", "verifying"]),
        (None, "extractive", "assistant_message_case_fallback.json", ["fallback"]),
        ("case_out_of_scope", "llm", "assistant_message_case_out_of_scope.json", []),
    ],
)
def test_case_analysis_mock(
    case_client: TestClient, scenario: str | None, generator: str, example: str, stages: list[str]
) -> None:
    headers = auth_headers(case_client)
    cid = case_client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]
    response = ask(case_client, cid, headers, sse=True, scenario=scenario, generator=generator, mode="case_analysis")
    frames = parse_sse(response.text)
    assert [p["stage"] for e, p in frames if e == "status"] == ["analyzing", "extracting_facts", "retrieving", *stages]
    answer = next(p for e, p in frames if e == "answer")
    expected = example_json(example)
    assert (answer["mode"], answer["status"], answer["case_analysis"]) == (
        "case_analysis",
        expected["status"],
        expected["case_analysis"],
    )
    assert answer["debug"] is None and answer["content"] == expected["content"]
    stored = case_client.get(f"{API}/conversations/{cid}/messages/{answer['id']}?include_debug=true", headers=headers)
    assert stored.json()["debug"]["check"] is None and stored.json()["mode"] == "case_analysis"
    assert case_client.get(f"{API}/meta").json()["case_analysis"]["enabled"] is True


def test_case_rate_limit_is_separate(make_client: Callable[..., TestClient]) -> None:
    """D29: RATE_LIMIT_CASE counts case questions only."""
    client = make_client(case_analysis_enabled=True, rate_limit_case="1/minute")
    headers = auth_headers(client)
    cid = client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]
    assert ask(client, cid, headers, mode="case_analysis").status_code == 200
    assert ask(client, cid, headers, mode="case_analysis").status_code == 429
    assert ask(client, cid, headers).status_code == 200  # lookup has its own counter


def test_send_unknown_conversation(client: TestClient, headers: dict[str, str]) -> None:
    response = ask(client, str(uuid4()), headers, sse=True)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_debug_block(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    answer = ask(client, conversation_id, headers, scenario="fallback", debug=True).json()
    debug = answer["debug"]
    assert debug["first_draft"]["check"]["errors"][0]["code"] == "E6"
    assert debug["analysis"]["normalized_question"] == QUESTION
    assert (debug["tries"], debug["fallback"]) == (2, True)
    plain = ask(client, conversation_id, headers).json()
    assert plain["debug"] is None

    url = f"{API}/conversations/{conversation_id}/messages"
    history = client.get(url, headers=headers).json()["items"]
    assert all(m["debug"] is None for m in history if m["role"] == "assistant")
    with_debug = client.get(url, params={"include_debug": True}, headers=headers).json()["items"]
    assert all(m["debug"] is not None for m in with_debug if m["role"] == "assistant")
    one = client.get(f"{url}/{plain['id']}", params={"include_debug": True}, headers=headers).json()
    assert one["debug"]["context"][0]["id"] == plain["citations"][0]["id"]


def test_message_history_pagination(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    answers = [ask(client, conversation_id, headers, content=f"Câu hỏi {i}").json() for i in range(3)]
    url = f"{API}/conversations/{conversation_id}/messages"
    first = client.get(url, params={"limit": 4}, headers=headers).json()
    assert [m["role"] for m in first["items"]] == ["user", "assistant", "user", "assistant"]
    assert first["items"][-1]["id"] == answers[2]["id"]
    assert first["items"][0]["content"] == "Câu hỏi 1"
    older = client.get(url, params={"limit": 4, "cursor": first["next_cursor"]}, headers=headers).json()
    assert [m["content"] for m in older["items"]] == ["Câu hỏi 0", answers[0]["content"]]
    assert older["next_cursor"] is None


def test_get_message_scoping(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    answer = ask(client, conversation_id, headers).json()
    other_conversation = client.post(f"{API}/conversations", headers=headers).json()["id"]
    assert (
        client.get(f"{API}/conversations/{other_conversation}/messages/{answer['id']}", headers=headers).status_code
        == 404
    )
    other_client = auth_headers(client)
    url = f"{API}/conversations/{conversation_id}/messages/{answer['id']}"
    assert client.get(url, headers=other_client).status_code == 404
    user = client.get(f"{API}/conversations/{conversation_id}/messages/{answer['reply_to']}", headers=headers).json()
    assert user["role"] == "user"


def test_heartbeat(make_client: Callable[..., TestClient]) -> None:
    client = make_client(sse_ping_seconds=0.05, mock_delay_min=0.4, mock_delay_max=0.4)
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    response = ask(client, conversation_id, headers, sse=True)
    assert ": ping\n\n" in response.text
    assert "ping" in [data for event, data in parse_sse(response.text) if event == ":"]


def test_disconnect_keeps_processing(make_client: Callable[..., TestClient]) -> None:
    client = make_client(validate=False, mock_delay_min=0.6, mock_delay_max=0.6)
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    url = f"{API}/conversations/{conversation_id}/messages"
    with client.stream("POST", url, json={"content": QUESTION}, headers={**headers, **SSE}) as response:
        lines = response.iter_lines()
        first, second = next(lines), next(lines)
        assert first == "event: message.created"
        created = parse_sse(f"{first}\n{second}\n\n")[0][1]
    message_url = f"{url}/{created['assistant_message_id']}"
    pending = client.get(message_url, headers=headers).json()
    assert pending["state"] == "pending"
    assert_matches(pending, "AssistantMessage")
    assert stable(pending) == stable(example_json("assistant_message_pending.json"))
    deadline = time.monotonic() + 5
    while (message := client.get(message_url, headers=headers).json())["state"] == "pending":
        assert time.monotonic() < deadline, "answer was not completed after the client disconnected"
        time.sleep(0.05)
    assert message["state"] == "completed"
    assert_matches(message, "AssistantMessage")


def test_pii_masked_before_storage(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    question = "Tôi tên A, SĐT 0912345678, email a@b.vn: bị lộ dữ liệu thì báo ai?"
    frames = parse_sse(ask(client, conversation_id, headers, sse=True, content=question).text)
    masked = "Tôi tên A, SĐT [SĐT], email [EMAIL]: bị lộ dữ liệu thì báo ai?"
    assert frames[0][1]["user_message"]["content"] == masked
    history = client.get(f"{API}/conversations/{conversation_id}/messages", headers=headers).json()
    assert history["items"][0]["content"] == masked
    conversation = client.get(f"{API}/conversations/{conversation_id}", headers=headers).json()
    assert conversation["title"] == masked[:60]


def test_queue_reports_position_then_refuses(make_client: Callable[..., TestClient]) -> None:
    client = make_client(validate=False, mock_delay_min=0.6, mock_delay_max=0.6, qa_max_queue=1)
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    url = f"{API}/conversations/{conversation_id}/messages"
    body = {"content": QUESTION}
    with client.stream("POST", url, json=body, headers={**headers, **SSE}) as running:
        assert next(running.iter_lines()) == "event: message.created"
        with client.stream("POST", url, json=body, headers={**headers, **SSE}) as waiting:
            lines = waiting.iter_lines()
            frames = parse_sse("\n".join(next(lines) for _ in range(6)) + "\n")
            assert [event for event, _ in frames] == ["message.created", "status"]
            assert frames[1][1] == {"stage": "queued", "queue_position": 1, "eta_seconds": 15}
            refused = client.post(url, json=body, headers=headers)
            assert refused.status_code == 503
            assert refused.json()["error"]["details"] == {"queue_size": 1, "eta_seconds": 30}
            assert int(refused.headers["Retry-After"]) >= 1


def test_questions_rate_limited_per_user(make_client: Callable[..., TestClient]) -> None:
    client = make_client(rate_limit_lookup="2/minute")
    alice, bob = auth_headers(client, "alice.rl"), auth_headers(client, "bob.rl")
    conversation_id = client.post(f"{API}/conversations", headers=alice).json()["id"]
    assert [ask(client, conversation_id, alice).status_code for _ in range(2)] == [200, 200]
    limited = ask(client, conversation_id, alice)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert 1 <= int(limited.headers["Retry-After"]) <= 60
    other = client.post(f"{API}/conversations", headers=bob).json()["id"]
    assert ask(client, other, bob).status_code == 200  # counted per user_id
    history = client.get(f"{API}/conversations/{conversation_id}/messages", headers=alice).json()
    assert len(history["items"]) == 4  # the refused question was not stored


# ---------------------------------------------------------------------- small talk (PRD appendix D, contract 8.17)
def test_small_talk_matches_example(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    frames = parse_sse(ask(client, conversation_id, headers, sse=True, content="Xin chào!").text)
    assert event_shape(frames) == event_shape(example_sse("sse_chitchat.txt"))  # no status events
    assert stable(frames[1][1]) == stable(example_json("assistant_message_chitchat.json"))
    conversation = client.get(f"{API}/conversations/{conversation_id}", headers=headers).json()
    assert (conversation["title"], conversation["message_count"]) == ("Xin chào!", 2)


def test_small_talk_skips_queue_and_engine(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    for scenario in ("busy", "failed"):  # neither the full queue nor an engine error reaches small talk
        body = ask(client, conversation_id, headers, scenario=scenario, content="cảm ơn", debug=True).json()
        assert (body["state"], body["status"], body["generator"], body["usage"], body["debug"]) == (
            "completed",
            "chitchat",
            None,
            None,
            None,
        )


def test_greeting_with_a_question_goes_to_the_engine(
    client: TestClient, headers: dict[str, str], conversation_id: str
) -> None:
    assert ask(client, conversation_id, headers, content=f"Xin chào, {QUESTION}").json()["status"] == "answered"


def test_small_talk_counts_for_the_rate_limit(make_client: Callable[..., TestClient]) -> None:
    client = make_client(rate_limit_lookup="1/minute")
    headers = auth_headers(client)
    conversation_id = client.post(f"{API}/conversations", headers=headers).json()["id"]
    assert ask(client, conversation_id, headers, content="xin chào").status_code == 200
    assert ask(client, conversation_id, headers).status_code == 429

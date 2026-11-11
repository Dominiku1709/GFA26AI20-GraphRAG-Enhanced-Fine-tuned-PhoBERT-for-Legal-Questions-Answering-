from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.conftest import API
from tests.helpers import auth_headers


def answer(client: TestClient, headers: dict[str, str], conversation_id: str, scenario: str = "answered") -> dict:
    return client.post(
        f"{API}/conversations/{conversation_id}/messages",
        json={"content": "Câu hỏi?"},
        headers={**headers, "X-Mock-Scenario": scenario},
    ).json()


def test_put_get_overwrite_delete(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    message = answer(client, headers, conversation_id)
    url = f"{API}/messages/{message['id']}/feedback"
    first = client.put(url, json={"score": -1, "note": "Khó đọc."}, headers=headers)
    assert first.status_code == 200
    assert (first.json()["score"], first.json()["note"]) == (-1, "Khó đọc.")
    second = client.put(url, json={"score": 1}, headers=headers).json()
    assert (second["score"], second["note"]) == (1, None)

    message_url = f"{API}/conversations/{conversation_id}/messages/{message['id']}"
    assert client.get(message_url, headers=headers).json()["feedback"] == second

    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(message_url, headers=headers).json()["feedback"] is None
    assert client.delete(url, headers=headers).status_code == 204  # no feedback left: still 204


def test_feedback_on_failed_answer_is_invalid_state(
    client: TestClient, headers: dict[str, str], conversation_id: str
) -> None:
    message = answer(client, headers, conversation_id, scenario="failed")
    response = client.put(f"{API}/messages/{message['id']}/feedback", json={"score": 1}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_STATE"


def test_feedback_not_found(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    message = answer(client, headers, conversation_id)
    for message_id in (str(uuid4()), message["reply_to"]):  # unknown id, user message
        response = client.put(f"{API}/messages/{message_id}/feedback", json={"score": 1}, headers=headers)
        assert response.status_code == 404
    other = auth_headers(client)
    assert client.put(f"{API}/messages/{message['id']}/feedback", json={"score": 1}, headers=other).status_code == 404
    assert client.delete(f"{API}/messages/{message['id']}/feedback", headers=other).status_code == 404


def test_feedback_hidden_after_conversation_deleted(
    client: TestClient, headers: dict[str, str], conversation_id: str
) -> None:
    message = answer(client, headers, conversation_id)
    client.delete(f"{API}/conversations/{conversation_id}", headers=headers)
    assert client.put(f"{API}/messages/{message['id']}/feedback", json={"score": 1}, headers=headers).status_code == 404


@pytest.mark.parametrize("body", [{"score": 0}, {"score": 2}, {}, {"score": 1, "note": "x" * 501}, {"score": "1"}])
def test_feedback_validation(client: TestClient, headers: dict[str, str], conversation_id: str, body: dict) -> None:
    message = answer(client, headers, conversation_id)
    response = client.put(f"{API}/messages/{message['id']}/feedback", json=body, headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

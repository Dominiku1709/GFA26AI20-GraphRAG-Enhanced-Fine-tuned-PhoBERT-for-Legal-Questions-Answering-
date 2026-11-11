import pytest
from fastapi.testclient import TestClient

from tests.conftest import API
from tests.helpers import auth_headers


def test_create_without_body(client: TestClient, headers: dict[str, str]) -> None:
    response = client.post(f"{API}/conversations", headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert (body["title"], body["message_count"], body["last_message_at"]) == (None, 0, None)


def test_create_with_title(client: TestClient, headers: dict[str, str]) -> None:
    body = client.post(f"{API}/conversations", json={"title": "Giấy phép ANM"}, headers=headers).json()
    assert body["title"] == "Giấy phép ANM"


@pytest.mark.parametrize("value", [None, "Bearer ", "Bearer garbage", "Basic dXNlcjpwYXNz"])
def test_token_required(client: TestClient, value: str | None) -> None:
    headers = {} if value is None else {"Authorization": value}
    response = client.post(f"{API}/conversations", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_token_checked_before_body(client: TestClient) -> None:
    response = client.post(f"{API}/conversations", json={"title": "x" * 500})
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_create_title_too_long(client: TestClient, headers: dict[str, str]) -> None:
    response = client.post(f"{API}/conversations", json={"title": "x" * 121}, headers=headers)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"]["fields"][0]["loc"] == ["body", "title"]


def test_list_pagination(client: TestClient, headers: dict[str, str]) -> None:
    ids = [client.post(f"{API}/conversations", json={"title": f"c{i}"}, headers=headers).json()["id"] for i in range(3)]
    first = client.get(f"{API}/conversations", params={"limit": 2}, headers=headers).json()
    assert [c["id"] for c in first["items"]] == [ids[2], ids[1]]
    assert first["next_cursor"] is not None
    second = client.get(f"{API}/conversations", params={"limit": 2, "cursor": first["next_cursor"]}, headers=headers)
    assert [c["id"] for c in second.json()["items"]] == [ids[0]]
    assert second.json()["next_cursor"] is None


def test_list_is_per_client(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    other = client.get(f"{API}/conversations", headers=auth_headers(client)).json()
    assert other["items"] == []
    assert [c["id"] for c in client.get(f"{API}/conversations", headers=headers).json()["items"]] == [conversation_id]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 51}, {"cursor": "%%%"}, {"cursor": "e30"}])
def test_list_invalid_params(client: TestClient, headers: dict[str, str], params: dict[str, object]) -> None:
    response = client.get(f"{API}/conversations", params=params, headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_get_rename_delete(client: TestClient, headers: dict[str, str], conversation_id: str) -> None:
    url = f"{API}/conversations/{conversation_id}"
    assert client.get(url, headers=headers).json()["id"] == conversation_id
    renamed = client.patch(url, json={"title": "Tên mới"}, headers=headers).json()
    assert renamed["title"] == "Tên mới"
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(url, headers=headers).status_code == 404
    assert client.get(f"{API}/conversations", headers=headers).json()["items"] == []
    assert client.delete(url, headers=headers).status_code == 404


@pytest.mark.parametrize("title", ["", "x" * 121, None])
def test_rename_invalid(client: TestClient, headers: dict[str, str], conversation_id: str, title: str | None) -> None:
    response = client.patch(f"{API}/conversations/{conversation_id}", json={"title": title}, headers=headers)
    assert response.status_code == 422


def test_other_client_gets_404(client: TestClient, conversation_id: str) -> None:
    other = auth_headers(client)
    url = f"{API}/conversations/{conversation_id}"
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, json={"title": "x"}, headers=other).status_code == 404
    assert client.delete(url, headers=other).status_code == 404


def test_malformed_id_is_404(client: TestClient, headers: dict[str, str]) -> None:
    response = client.get(f"{API}/conversations/not-a-uuid", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"

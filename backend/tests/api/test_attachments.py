"""Attachment endpoints #23-#28 before DK1 (contract v2.3.0): declared, behind the user token, switched off."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.conftest import API

AID = str(uuid4())
PNG = {"file": ("mau.png", b"\x89PNG\r\n\x1a\n", "image/png")}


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
def test_switched_off_until_dk1(
    client: TestClient, headers: dict[str, str], conversation_id: str, method: str, path: str, kwargs: dict
) -> None:
    url = API + path.format(cid=conversation_id)
    response = client.request(method, url, headers=headers, **kwargs)
    assert response.status_code == 409 and response.json()["error"]["code"] == "MODE_UNAVAILABLE"
    assert client.request(method, url, **kwargs).status_code == 401

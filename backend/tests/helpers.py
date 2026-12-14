"""Contract helpers shared by api and contract tests."""

import json
import re
from functools import cache
from typing import Any
from uuid import uuid4

import httpx
import yaml
from jsonschema import Draft202012Validator, FormatChecker

from app.core.config import API_PREFIX, REPO_DIR

CONTRACT_DIR = REPO_DIR / "contract"
EXAMPLES_DIR = CONTRACT_DIR / "examples"
SSE_SCHEMAS = {
    "message.created": "SseMessageCreated",
    "status": "SseStatus",
    "answer": "AssistantMessage",
    "done": "SseDone",
    "error": "SseError",
}


def auth_headers(client: Any, username: str | None = None, password: str = "mat-khau-123") -> dict[str, str]:
    """Register a fresh user on this app and return its `Authorization` header."""
    username = username or f"u_{uuid4().hex[:12]}"
    response = client.post(f"{API_PREFIX}/auth/register", json={"username": username, "password": password})
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@cache
def contract_spec() -> dict[str, Any]:
    return yaml.safe_load((CONTRACT_DIR / "openapi.yaml").read_text(encoding="utf-8"))


@cache
def _validator(schema_name: str) -> Draft202012Validator:
    root = {"components": contract_spec()["components"], "$ref": f"#/components/schemas/{schema_name}"}
    return Draft202012Validator(root, format_checker=FormatChecker())


def assert_matches(instance: Any, schema_name: str) -> None:
    """Validate a payload against a schema of `contract/openapi.yaml` (fails with every error listed)."""
    errors = [f"{list(e.absolute_path)}: {e.message[:200]}" for e in _validator(schema_name).iter_errors(instance)]
    assert not errors, f"{schema_name} mismatch:\n" + "\n".join(errors)


def parse_sse(text: str) -> list[tuple[str, Any]]:
    """Frames of an SSE body as (event, data); heartbeats come back as (":", comment)."""
    frames: list[tuple[str, Any]] = []
    for block in text.replace("\r\n", "\n").split("\n\n"):
        if not block.strip():
            continue
        if block.startswith(":"):
            frames.append((":", block[1:].strip()))
            continue
        fields = dict(line.split(": ", 1) for line in block.split("\n"))
        frames.append((fields["event"], json.loads(fields["data"])))
    return frames


def _path_regex(template: str) -> re.Pattern[str]:
    return re.compile("^" + re.sub(r"\\\{[^/]+?\\\}", "[^/]+", re.escape(template)) + "$")


@cache
def _contract_operations() -> list[tuple[re.Pattern[str], str, dict[str, Any]]]:
    return [
        (_path_regex(path), method, op)
        for path, item in contract_spec()["paths"].items()
        for method, op in item.items()
        if method != "parameters"
    ]


def _resolve(obj: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in obj:
        section, name = obj["$ref"].split("/")[-2:]
        obj = contract_spec()["components"][section][name]
    return obj


def _schema_name(schema: dict[str, Any]) -> str:
    return schema["$ref"].rsplit("/", 1)[-1]


def validate_response(response: httpx.Response, api_prefix: str) -> None:
    """Check status code, media type and body of any API response against the contract."""
    path = response.request.url.path.removeprefix(api_prefix)
    method = response.request.method.lower()
    operation = next((op for regex, m, op in _contract_operations() if m == method and regex.match(path)), None)
    media = response.headers.get("content-type", "").split(";")[0].strip()
    if operation is None:  # unknown route / method: still an ErrorResponse when it is an error
        if response.status_code >= 400 and media == "application/json":
            assert_matches(response.json(), "ErrorResponse")
        return
    code = str(response.status_code)
    assert code in operation["responses"], f"{method.upper()} {path}: status {code} not in the contract"
    content = _resolve(operation["responses"][code]).get("content", {})
    if not content:
        assert not response.content, f"{method.upper()} {path}: {code} must have no body"
        return
    assert media in content, f"{method.upper()} {path}: media type {media!r} not in the contract"
    if media == "text/event-stream":
        frames = [f for f in parse_sse(response.text) if f[0] != ":"]
        events = content[media]["x-sse-events"]
        assert frames and frames[0][0] == "message.created", "stream must start with message.created"
        assert frames[-1][0] in ("done", "error"), "stream must end with done or error"
        for event, data in frames:
            assert_matches(data, _schema_name(events[event]))
        return
    assert_matches(response.json(), _schema_name(content[media]["schema"]))


def example_sse(name: str) -> list[tuple[str, Any]]:
    return parse_sse((EXAMPLES_DIR / name).read_text(encoding="utf-8"))


def example_json(name: str) -> Any:
    return json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))


def event_shape(frames: list[tuple[str, Any]]) -> list[str]:
    """Event names with the stage for `status` events, heartbeats dropped (e.g. `status:queued`)."""
    return [f"{event}:{data['stage']}" if event == "status" else event for event, data in frames if event != ":"]


def real_reader(client: Any) -> Any:
    """Mock mode reads files with the mock reader; switch this client to the real pipeline."""
    from app.services.attachment_service import build_reader

    state = client.app.state
    state.services.attachments._reader = build_reader(state.settings, ["13/2023/NĐ-CP"])
    return client

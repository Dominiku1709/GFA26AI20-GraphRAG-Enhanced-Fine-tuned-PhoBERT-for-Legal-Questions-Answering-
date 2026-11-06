"""`/openapi.json` shaped like `contract/openapi.yaml` (checked by tests/contract)."""

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from pydantic.json_schema import models_json_schema

from app.core.config import API_PREFIX
from app.schemas.events import SseDone, SseError, SseMessageCreated, SseStatus
from app.schemas.message import AssistantMessage

REF = "#/components/schemas/{model}"
SSE_EVENTS = {
    "message.created": SseMessageCreated,
    "status": SseStatus,
    "answer": AssistantMessage,
    "done": SseDone,
    "error": SseError,
}
SSE_OPERATION = (f"{API_PREFIX}/conversations/{{conversation_id}}/messages", "post")
_FASTAPI_VALIDATION_SCHEMAS = ("HTTPValidationError", "ValidationError")


def build_openapi(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        openapi_version=app.openapi_version,
        summary=app.summary,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
        separate_input_output_schemas=app.separate_input_output_schemas,
    )
    _drop_default_validation_errors(schema)
    _add_sse_events(schema)
    app.openapi_schema = schema
    return schema


def _drop_default_validation_errors(schema: dict[str, Any]) -> None:
    """FastAPI adds `422 HTTPValidationError` to every operation; the contract declares 422 `ErrorResponse` instead."""
    for operations in schema["paths"].values():
        for operation in operations.values():
            response = operation.get("responses", {}).get("422")
            ref = (response or {}).get("content", {}).get("application/json", {}).get("schema", {}).get("$ref", "")
            if ref.endswith("/HTTPValidationError"):
                del operation["responses"]["422"]
    for name in _FASTAPI_VALIDATION_SCHEMAS:
        schema["components"]["schemas"].pop(name, None)


def _add_sse_events(schema: dict[str, Any]) -> None:
    _, defs = models_json_schema([(model, "validation") for model in SSE_EVENTS.values()], ref_template=REF)
    components = schema["components"]["schemas"]
    for name, definition in defs.get("$defs", {}).items():
        components.setdefault(name, definition)
    path, method = SSE_OPERATION
    stream = schema["paths"][path][method]["responses"]["200"]["content"]["text/event-stream"]
    stream["x-sse-events"] = {event: {"$ref": REF.format(model=model.__name__)} for event, model in SSE_EVENTS.items()}

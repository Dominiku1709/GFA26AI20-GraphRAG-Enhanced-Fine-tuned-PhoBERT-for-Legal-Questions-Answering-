import json
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sse_starlette import EventSourceResponse, ServerSentEvent

from app.api.deps import CurrentUserDep, ServicesDep, get_mock_scenario, get_settings
from app.api.v1.conversations import Cursor, Limit
from app.api.v1.responses import errors
from app.core.config import Settings
from app.schemas.message import AssistantMessage, Message, MessagePage, SendMessageRequest
from app.services.qa_service import Submission

router = APIRouter(tags=["messages"])

IncludeDebug = Annotated[bool, Query(description="Include the `debug` block in assistant messages.")]
TERMINAL_EVENTS = frozenset({"done", "error"})
SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}  # contract 8.4

SEND_MESSAGE_DESCRIPTION = """\
Response mode is chosen by the `Accept` header:
* `text/event-stream`: progress events, then the verified answer (see `x-sse-events`).
* `application/json`: blocks until the answer is ready and returns the `AssistantMessage`.

Errors detected before processing starts (validation, rate limit, full queue, unknown conversation)
are returned as normal HTTP errors with `ErrorResponse`, never as a stream.
If the client disconnects, processing continues and the result is stored; recover it with
`GET /conversations/{conversation_id}/messages/{message_id}` using `assistant_message_id`.

v2.3.0: attachment errors (`ATTACHMENT_*`) are also detected before processing starts, so they are normal
HTTP errors too: every attachment must be `ready`, unexpired and belong to this conversation and user.
"""

SSE_STREAM_SCHEMA = {
    "type": "string",
    "description": (
        "`event: <name>` / `data: <JSON>` frames. Order:\n"
        "message.created → status (0..n) → answer → done, or message.created → status (0..n) → error.\n"
        "A comment line `: ping` is sent every 15 s while waiting."
    ),
}


@router.get(
    "/conversations/{conversation_id}/messages",
    operation_id="listMessages",
    summary="Message history",
    description=(
        "The first page holds the most recent `limit` messages. Items inside a page are in chronological\n"
        "order (oldest first). `next_cursor` points to the page of OLDER messages (scroll up), null when none."
    ),
    responses=errors(401, 404, 422),
)
async def list_messages(
    services: ServicesDep,
    user: CurrentUserDep,
    conversation_id: UUID,
    limit: Limit = 20,
    cursor: Cursor = None,
    include_debug: IncludeDebug = False,
) -> MessagePage:
    return await services.conversations.list_messages(
        user.id, conversation_id, limit, cursor, include_debug=include_debug
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=AssistantMessage,
    operation_id="sendMessage",
    summary="Ask a question",
    description=SEND_MESSAGE_DESCRIPTION,
    response_description="Answer stream (SSE) or final answer (JSON)",
    responses={
        200: {"content": {"text/event-stream": {"schema": SSE_STREAM_SCHEMA}}},
        **errors(401, 404, 409, 410, 422, 429, 503),
    },
)
async def send_message(
    request: Request,
    services: ServicesDep,
    user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
    scenario: Annotated[str, Depends(get_mock_scenario)],
    conversation_id: UUID,
    body: SendMessageRequest,
) -> AssistantMessage | EventSourceResponse:
    submission = await services.qa.submit(user.id, conversation_id, body, scenario)
    if "text/event-stream" not in request.headers.get("accept", ""):
        return await submission.result
    return EventSourceResponse(
        _sse_frames(submission),
        headers=SSE_HEADERS,
        ping=settings.sse_ping_seconds,
        sep="\n",
        ping_message_factory=lambda: ServerSentEvent(comment="ping", sep="\n"),
    )


async def _sse_frames(submission: Submission) -> AsyncIterator[dict[str, str]]:
    """Relays the processing task's events. Cancelled on disconnect; the task itself keeps running."""
    while True:
        name, payload = await submission.events.get()
        yield {"event": name, "data": json.dumps(payload.model_dump(mode="json"), ensure_ascii=False)}
        if name in TERMINAL_EVENTS:
            return


@router.get(
    "/conversations/{conversation_id}/messages/{message_id}",
    operation_id="getMessage",
    summary="One message (used to recover an answer after a dropped stream; poll while `state` is `pending`)",
    responses=errors(401, 404),
)
async def get_message(
    services: ServicesDep,
    user: CurrentUserDep,
    conversation_id: UUID,
    message_id: UUID,
    include_debug: IncludeDebug = False,
) -> Message:
    return await services.conversations.get_message(user.id, conversation_id, message_id, include_debug=include_debug)

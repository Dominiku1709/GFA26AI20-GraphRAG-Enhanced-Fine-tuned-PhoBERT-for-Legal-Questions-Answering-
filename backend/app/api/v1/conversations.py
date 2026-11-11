from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.deps import CurrentUserDep, ServicesDep
from app.api.v1.responses import errors
from app.schemas.conversation import Conversation, ConversationCreate, ConversationPage, ConversationUpdate

router = APIRouter(tags=["conversations"])

Limit = Annotated[int, Query(ge=1, le=50)]
Cursor = Annotated[str | None, Query(description="Opaque value copied from `next_cursor` of the previous page.")]


@router.post(
    "/conversations",
    status_code=status.HTTP_201_CREATED,
    operation_id="createConversation",
    summary="Create a conversation for the current user",
    responses=errors(401, 422),
)
async def create_conversation(
    services: ServicesDep, user: CurrentUserDep, body: ConversationCreate | None = None
) -> Conversation:
    return await services.conversations.create(user.id, body.title if body else None)


@router.get(
    "/conversations",
    operation_id="listConversations",
    summary="Conversations of the current user, most recently updated first",
    responses=errors(401, 422),
)
async def list_conversations(
    services: ServicesDep, user: CurrentUserDep, limit: Limit = 20, cursor: Cursor = None
) -> ConversationPage:
    return await services.conversations.list(user.id, limit, cursor)


@router.get(
    "/conversations/{conversation_id}",
    operation_id="getConversation",
    summary="One conversation",
    responses=errors(401, 404),
)
async def get_conversation(services: ServicesDep, user: CurrentUserDep, conversation_id: UUID) -> Conversation:
    return await services.conversations.get(user.id, conversation_id)


@router.patch(
    "/conversations/{conversation_id}",
    operation_id="updateConversation",
    summary="Rename a conversation",
    responses=errors(401, 404, 422),
)
async def update_conversation(
    services: ServicesDep, user: CurrentUserDep, conversation_id: UUID, body: ConversationUpdate
) -> Conversation:
    return await services.conversations.rename(user.id, conversation_id, body.title)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteConversation",
    summary="Delete a conversation (soft delete; it disappears from every list immediately)",
    responses=errors(401, 404),
)
async def delete_conversation(services: ServicesDep, user: CurrentUserDep, conversation_id: UUID) -> Response:
    await services.conversations.delete(user.id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

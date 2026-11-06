from uuid import UUID

from fastapi import APIRouter, Response, status

from app.api.deps import ClientIdDep, ServicesDep
from app.api.v1.responses import errors
from app.schemas.feedback import Feedback, FeedbackRequest

router = APIRouter(tags=["feedback"])


@router.put(
    "/messages/{message_id}/feedback",
    operation_id="putFeedback",
    summary="Set 👍 / 👎 on an assistant answer (idempotent; sending again overwrites)",
    responses=errors(400, 404, 409, 422),
)
async def put_feedback(
    services: ServicesDep, client_id: ClientIdDep, message_id: UUID, body: FeedbackRequest
) -> Feedback:
    return await services.conversations.put_feedback(client_id, message_id, body)


@router.delete(
    "/messages/{message_id}/feedback",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteFeedback",
    summary="Remove feedback (un-click the thumb)",
    response_description="Removed (also returned when there was no feedback)",
    responses=errors(400, 404),
)
async def delete_feedback(services: ServicesDep, client_id: ClientIdDep, message_id: UUID) -> Response:
    await services.conversations.delete_feedback(client_id, message_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

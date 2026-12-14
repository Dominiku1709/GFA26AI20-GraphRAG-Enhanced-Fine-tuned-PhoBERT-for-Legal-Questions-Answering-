"""Attachment endpoints #23-#28 (contract v2.3.0, PRD appendix E.7.1).

DK0: the contract is in place but the feature is not built yet, so every endpoint answers `409 MODE_UNAVAILABLE`
(as with `ATTACHMENTS_ENABLED=false`, D42). DK1 replaces the bodies with calls to the attachment service.
"""

from typing import NoReturn
from uuid import UUID

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUserDep
from app.api.v1.responses import errors
from app.core.errors import ApiError, ErrorCode
from app.schemas.attachment import Attachment, AttachmentList, AttachmentText, AttachmentTextUpdate

router = APIRouter(tags=["attachments"])

MSG_ATTACHMENTS_UNAVAILABLE = "Tính năng tệp đính kèm hiện chưa được bật."

# shortcut: declared by hand because parsing multipart needs python-multipart, added with the upload itself in DK1
UPLOAD_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {"file": {"type": "string", "format": "binary", "description": "JPEG, PNG or PDF."}},
                }
            }
        },
    }
}


def _unavailable() -> NoReturn:
    raise ApiError(ErrorCode.MODE_UNAVAILABLE, MSG_ATTACHMENTS_UNAVAILABLE, 409)


@router.post(
    "/conversations/{conversation_id}/attachments",
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="uploadAttachment",
    summary="Attach an image or PDF to a conversation (v2.3.0, experimental)",
    response_description="Accepted; the text is being read",
    responses=errors(401, 404, 409, 415, 422, 429),
    openapi_extra=UPLOAD_BODY,
)
async def upload_attachment(user: CurrentUserDep, conversation_id: UUID) -> Attachment:
    _unavailable()


@router.get(
    "/conversations/{conversation_id}/attachments",
    operation_id="listAttachments",
    summary="Unexpired attachments of a conversation, by `index` (no pagination, at most `max_per_conversation`)",
    responses=errors(401, 404, 409),
)
async def list_attachments(user: CurrentUserDep, conversation_id: UUID) -> AttachmentList:
    _unavailable()


@router.get(
    "/attachments/{attachment_id}",
    operation_id="getAttachment",
    summary="One attachment (poll while `status = processing`)",
    responses=errors(401, 404, 409, 410),
)
async def get_attachment(user: CurrentUserDep, attachment_id: UUID) -> Attachment:
    _unavailable()


@router.delete(
    "/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteAttachment",
    summary="Delete an attachment and its text now (answers that used it keep their own result)",
    responses=errors(401, 404, 409, 410),
)
async def delete_attachment(user: CurrentUserDep, attachment_id: UUID) -> None:
    _unavailable()


@router.get(
    "/attachments/{attachment_id}/text",
    operation_id="getAttachmentText",
    summary="Text read from the attachment, by page and chunk (PII masked)",
    responses=errors(401, 404, 409, 410),
)
async def get_attachment_text(user: CurrentUserDep, attachment_id: UUID) -> AttachmentText:
    _unavailable()


@router.patch(
    "/attachments/{attachment_id}/text",
    operation_id="updateAttachmentText",
    summary="Correct the text of one chunk (masked again before it is stored); returns the whole text",
    responses=errors(401, 404, 409, 410, 422),
)
async def update_attachment_text(
    user: CurrentUserDep, attachment_id: UUID, body: AttachmentTextUpdate
) -> AttachmentText:
    _unavailable()

"""Attachment endpoints #23-#28 (contract v2.3.0, PRD appendix E.7.1).

Every endpoint answers `409 MODE_UNAVAILABLE` while `ATTACHMENTS_ENABLED=false` (D42).
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from starlette.datastructures import UploadFile  # what request.form() returns (fastapi.UploadFile is a subclass)
from starlette.formparsers import MultiPartParser

from app.api.deps import CurrentUserDep, ServicesDep, get_mock_scenario
from app.api.v1.responses import errors
from app.schemas.attachment import Attachment, AttachmentList, AttachmentText, AttachmentTextUpdate
from app.services.attachment_service import MSG_NO_FILE, validation_error

router = APIRouter(tags=["attachments"])

# Files up to this size stay in memory while the form is parsed, so the original never touches the disk (D38).
# shortcut: fixed above the default ATTACH_MAX_MB (10); raise it together with ATTACH_MAX_MB
MultiPartParser.spool_max_size = 16 * 1024 * 1024

# The file is read from the request by hand (size checks first), so the body is declared here for the schema.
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


@router.post(
    "/conversations/{conversation_id}/attachments",
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="uploadAttachment",
    summary="Attach an image or PDF to a conversation (v2.3.0, experimental)",
    response_description="Accepted; the text is being read",
    responses=errors(401, 404, 409, 415, 422, 429),
    openapi_extra=UPLOAD_BODY,
)
async def upload_attachment(
    services: ServicesDep,
    user: CurrentUserDep,
    conversation_id: UUID,
    request: Request,
    scenario: Annotated[str, Depends(get_mock_scenario)],
) -> Attachment:
    attachments = services.attachments
    await attachments.before_upload(user.id, conversation_id, request.headers.get("content-length"))
    form = await request.form(max_files=1, max_fields=1)  # a malformed body => 400 => 422 VALIDATION_ERROR
    try:
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            raise validation_error(["body", "file"], MSG_NO_FILE)
        data = await upload.read(attachments.max_bytes + 1)
        filename = upload.filename
    finally:
        await form.close()
    return await attachments.upload(user.id, conversation_id, filename, data, scenario)


@router.get(
    "/conversations/{conversation_id}/attachments",
    operation_id="listAttachments",
    summary="Unexpired attachments of a conversation, by `index` (no pagination, at most `max_per_conversation`)",
    responses=errors(401, 404, 409),
)
async def list_attachments(services: ServicesDep, user: CurrentUserDep, conversation_id: UUID) -> AttachmentList:
    return await services.attachments.list(user.id, conversation_id)


@router.get(
    "/attachments/{attachment_id}",
    operation_id="getAttachment",
    summary="One attachment (poll while `status = processing`)",
    responses=errors(401, 404, 409, 410),
)
async def get_attachment(services: ServicesDep, user: CurrentUserDep, attachment_id: UUID) -> Attachment:
    return await services.attachments.get(user.id, attachment_id)


@router.delete(
    "/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="deleteAttachment",
    summary="Delete an attachment and its text now (answers that used it keep their own result)",
    responses=errors(401, 404, 409, 410),
)
async def delete_attachment(services: ServicesDep, user: CurrentUserDep, attachment_id: UUID) -> Response:
    await services.attachments.delete(user.id, attachment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/attachments/{attachment_id}/text",
    operation_id="getAttachmentText",
    summary="Text read from the attachment, by page and chunk (PII masked)",
    responses=errors(401, 404, 409, 410),
)
async def get_attachment_text(services: ServicesDep, user: CurrentUserDep, attachment_id: UUID) -> AttachmentText:
    return await services.attachments.text(user.id, attachment_id)


@router.patch(
    "/attachments/{attachment_id}/text",
    operation_id="updateAttachmentText",
    summary="Correct the text of one chunk (masked again before it is stored); returns the whole text",
    responses=errors(401, 404, 409, 410, 422),
)
async def update_attachment_text(
    services: ServicesDep, user: CurrentUserDep, attachment_id: UUID, body: AttachmentTextUpdate
) -> AttachmentText:
    return await services.attachments.update_text(user.id, attachment_id, body.chunk_id, body.text)

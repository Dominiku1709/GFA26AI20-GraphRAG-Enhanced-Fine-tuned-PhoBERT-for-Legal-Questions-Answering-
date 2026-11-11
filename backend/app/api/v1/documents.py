from typing import Annotated

from fastapi import APIRouter, Path

from app.api.deps import CurrentUserDep, ServicesDep
from app.api.v1.responses import errors
from app.schemas.common import UNIT_ID_PATTERN
from app.schemas.document import DocumentList, DocumentOutline, Unit

router = APIRouter(tags=["documents"])


@router.get(
    "/documents",
    operation_id="listDocuments",
    summary="All legal documents known to the system (no pagination, 16 items)",
    responses=errors(401),
)
async def list_documents(services: ServicesDep, _: CurrentUserDep) -> DocumentList:
    return services.documents.list_documents()


@router.get(
    "/documents/{doc_id}/outline",
    operation_id="getDocumentOutline",
    summary="Table of contents of one document (chapter → section → article; no clauses or points)",
    responses=errors(401, 404),
)
async def get_document_outline(
    services: ServicesDep, _: CurrentUserDep, doc_id: Annotated[str, Path(examples=["ND332_2026"])]
) -> DocumentOutline:
    return services.documents.get_outline(doc_id)


@router.get(
    "/units/{unit_id}",
    operation_id="getUnit",
    summary="Full text of one legal unit (chapter / section / article / clause / point)",
    responses=errors(401, 404),
)
async def get_unit(
    services: ServicesDep, _: CurrentUserDep, unit_id: Annotated[str, Path(pattern=UNIT_ID_PATTERN)]
) -> Unit:
    return services.documents.get_unit(unit_id)

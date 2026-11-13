from fastapi import APIRouter

from app.api.deps import ServicesDep
from app.schemas.system import Health, Meta

router = APIRouter(tags=["system"])


@router.get("/health", operation_id="getHealth", summary="Status of the API and its dependencies")
async def get_health(services: ServicesDep) -> Health:
    return await services.system.health()


@router.get(
    "/meta",
    operation_id="getMeta",
    summary="Static information about the running system (model, corpus, limits, fixed texts)",
)
async def get_meta(services: ServicesDep) -> Meta:
    return services.system.meta()

from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AdminDep, ServicesDep
from app.api.v1.conversations import Cursor, Limit
from app.api.v1.responses import errors
from app.schemas.admin import AdminFeedbackPage, AdminLoginRequest, AdminMe, AdminStats, AdminToken
from app.schemas.feedback import FeedbackScoreQuery

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post(
    "/login",
    operation_id="adminLogin",
    summary="Log in as an admin (accounts are configured on the server, there is no sign-up)",
    responses=errors(401, 422, 429),
)
async def admin_login(services: ServicesDep, body: AdminLoginRequest) -> AdminToken:
    return await services.admin.login(body.username, body.password)


@router.get(
    "/me",
    operation_id="adminMe",
    summary="Check the current admin token (call on page load)",
    responses=errors(401),
)
async def admin_me(admin: AdminDep) -> AdminMe:
    return admin


@router.get(
    "/feedback",
    operation_id="adminListFeedback",
    summary="Feedback with the question and answer it refers to (PII already masked), newest first",
    responses=errors(401, 422),
)
async def admin_list_feedback(
    services: ServicesDep,
    _: AdminDep,
    score: Annotated[FeedbackScoreQuery | None, Query(description="Filter by thumb; omit for both.")] = None,
    limit: Limit = 20,
    cursor: Cursor = None,
) -> AdminFeedbackPage:
    return await services.stats.feedback_page(score, limit, cursor)


@router.get(
    "/stats",
    operation_id="adminStats",
    summary="Aggregated usage, quality and performance statistics",
    responses=errors(401, 422),
)
async def admin_stats(
    services: ServicesDep,
    _: AdminDep,
    date_from: Annotated[
        date | None, Query(alias="from", description="Inclusive start date (UTC). Default = 30 days before `to`.")
    ] = None,
    date_to: Annotated[date | None, Query(alias="to", description="Inclusive end date (UTC). Default = today.")] = None,
) -> AdminStats:
    return await services.stats.stats(date_from, date_to, datetime.now(UTC).date())  # periods are UTC dates (contract)

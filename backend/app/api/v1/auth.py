from fastapi import APIRouter, Request, status

from app.api.deps import CurrentUserDep, ServicesDep
from app.api.v1.responses import errors
from app.schemas.auth import AuthToken, LoginRequest, RegisterRequest, User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    operation_id="register",
    summary="Create a user account (username + password, no email) and log in",
    responses=errors(409, 422, 429),
)
async def register(services: ServicesDep, request: Request, body: RegisterRequest) -> AuthToken:
    # Behind nginx this is X-Forwarded-For: compose sets FORWARDED_ALLOW_IPS for uvicorn.
    # shortcut: behind Cloudflare Tunnel take CF-Connecting-IP / check the hop chain, when the hosting PRD exists
    client_ip = request.client.host if request.client else "unknown"
    return await services.users.register(body, client_ip)


@router.post("/login", operation_id="login", summary="Log in as a user", responses=errors(401, 422, 429))
async def login(services: ServicesDep, body: LoginRequest) -> AuthToken:
    return await services.users.login(body)


@router.get(
    "/me", operation_id="getMe", summary="The user of the current token (call on page load)", responses=errors(401)
)
async def get_me(user: CurrentUserDep) -> User:
    return user

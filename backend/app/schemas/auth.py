from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.common import ApiModel, UtcDateTime

USERNAME_PATTERN = r"^[a-z0-9._]{3,32}$"


class RegisterRequest(ApiModel):
    username: Annotated[
        str,
        Field(
            pattern=USERNAME_PATTERN,
            description="The server trims and lowercases before checking; unique case-insensitively.",
        ),
    ]
    password: Annotated[str, Field(min_length=8, max_length=128)]

    @field_validator("username", mode="before")
    @classmethod
    def _normalize(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) else value  # before the pattern check (contract 7.1)


class LoginRequest(ApiModel):
    username: Annotated[str, Field(min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=1, max_length=256)]
    remember: Annotated[
        bool,
        Field(
            description="`true` → longer-lived token (`USER_TOKEN_TTL_REMEMBER_DAYS`, default 30 days) instead of "
            "`USER_TOKEN_TTL_HOURS` (default 12 hours)."
        ),
    ] = False


class User(ApiModel):
    id: UUID
    username: str
    created_at: UtcDateTime


class AuthToken(ApiModel):
    access_token: str
    token_type: Literal["bearer"]
    expires_at: UtcDateTime
    user: User

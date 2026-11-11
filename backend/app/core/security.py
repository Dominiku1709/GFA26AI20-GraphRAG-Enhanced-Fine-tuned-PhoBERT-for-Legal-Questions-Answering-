"""Argon2 passwords and HS256 JWTs shared by user and admin auth (PRD D16, D21; API_CONTRACT.md 8.13-8.14).

User and admin tokens use different secrets and a different `aud`, so one kind is never accepted for the other.
"""

import logging
from datetime import datetime
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.errors import MSG_UNAUTHORIZED, ApiError, ErrorCode

logger = logging.getLogger(__name__)

JWT_ALGORITHM = "HS256"
MSG_INVALID_CREDENTIALS = "Sai tên đăng nhập hoặc mật khẩu."

Audience = Literal["user", "admin"]


def unauthorized() -> ApiError:
    return ApiError(ErrorCode.UNAUTHORIZED, MSG_UNAUTHORIZED, 401, headers={"WWW-Authenticate": "Bearer"})


def invalid_credentials() -> ApiError:
    return ApiError(ErrorCode.INVALID_CREDENTIALS, MSG_INVALID_CREDENTIALS, 401)


def rate_limited(retry_after: int, message: str) -> ApiError:
    return ApiError(ErrorCode.RATE_LIMITED, message, 429, headers={"Retry-After": str(retry_after)})


class Passwords:
    def __init__(self) -> None:
        self._hasher = PasswordHasher()
        # Checked against when the account does not exist, so both cases take the same time.
        self._dummy_hash = self._hasher.hash("not-a-real-account")

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password_hash: str | None, password: str) -> bool:
        """False for a missing account too (after the same amount of work)."""
        try:
            return self._hasher.verify(password_hash or self._dummy_hash, password) and password_hash is not None
        except InvalidHashError:
            logger.warning("Stored password hash is not a valid argon2 hash")
            return False
        except VerificationError:
            return False


def issue_token(secret: str, audience: Audience, subject: str, issued_at: datetime, expires_at: datetime) -> str:
    claims = {"sub": subject, "aud": audience, "iat": int(issued_at.timestamp()), "exp": int(expires_at.timestamp())}
    return jwt.encode(claims, secret, algorithm=JWT_ALGORITHM)


def read_token(secret: str, audience: Audience, token: str | None, now: datetime) -> dict[str, Any]:
    """Claims of a valid, unexpired token of this audience; raises 401 `UNAUTHORIZED` otherwise."""
    if not token:
        raise unauthorized()
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=[JWT_ALGORITHM],
            audience=audience,
            options={"require": ["sub", "aud", "exp"], "verify_exp": False},
        )
    except jwt.PyJWTError as exc:
        raise unauthorized() from exc
    if claims["exp"] <= now.timestamp():  # checked here so tests can move the clock
        raise unauthorized()
    return claims

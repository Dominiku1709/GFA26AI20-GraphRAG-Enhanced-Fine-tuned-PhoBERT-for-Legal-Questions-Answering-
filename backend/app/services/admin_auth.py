"""Read-only admin accounts from `ADMIN_ACCOUNTS` + HS256 JWT (PRD D16, 10.2; API_CONTRACT.md section 7)."""

import logging
import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.errors import ApiError, ErrorCode
from app.schemas.admin import AdminMe, AdminToken
from app.services.rate_limit import InMemoryRateLimiter

logger = logging.getLogger(__name__)

JWT_ALGORITHM = "HS256"
MSG_INVALID_CREDENTIALS = "Sai tên đăng nhập hoặc mật khẩu."
MSG_UNAUTHORIZED = "Phiên đăng nhập không hợp lệ hoặc đã hết hạn."

# Argon2 hashes contain commas (`m=65536,t=3,p=4`), so entries are split only before `<username>:$argon2`.
_ENTRY_SEPARATOR = re.compile(r",\s*(?=[^,:\s]+:\$argon2)")


def parse_admin_accounts(raw: str) -> dict[str, str]:
    """`user1:$argon2id$...,user2:$argon2id$...` -> {username: hash}."""
    accounts: dict[str, str] = {}
    for entry in filter(None, (part.strip() for part in _ENTRY_SEPARATOR.split(raw.strip()))):
        username, sep, password_hash = entry.partition(":")
        if not sep or not username or not password_hash.startswith("$argon2"):
            raise ValueError("ADMIN_ACCOUNTS: mỗi mục phải có dạng 'username:<argon2 hash>'")
        accounts[username] = password_hash
    return accounts


def unauthorized() -> ApiError:
    return ApiError(ErrorCode.UNAUTHORIZED, MSG_UNAUTHORIZED, 401, headers={"WWW-Authenticate": "Bearer"})


class AdminAuth:
    def __init__(
        self,
        accounts: dict[str, str],
        secret: str,
        ttl_hours: int,
        login_limiter: InMemoryRateLimiter,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._accounts = accounts
        self._secret = secret
        self._ttl = timedelta(hours=ttl_hours)
        self._limiter = login_limiter
        self._clock = clock
        self._hasher = PasswordHasher()
        # Verified against when the username is unknown, so both cases take the same time.
        self._dummy_hash = self._hasher.hash("not-a-real-account")

    def login(self, username: str, password: str) -> AdminToken:
        retry_after = self._limiter.hit(username)
        if retry_after is not None:
            raise ApiError(
                ErrorCode.RATE_LIMITED,
                f"Đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {retry_after} giây.",
                429,
                headers={"Retry-After": str(retry_after)},
            )
        password_hash = self._accounts.get(username)
        if not self._verify(password_hash or self._dummy_hash, password) or password_hash is None:
            logger.info("Admin login failed")
            raise ApiError(ErrorCode.INVALID_CREDENTIALS, MSG_INVALID_CREDENTIALS, 401)
        now = self._clock()
        expires_at = (now + self._ttl).replace(microsecond=0)
        claims = {"sub": username, "iat": int(now.timestamp()), "exp": int(expires_at.timestamp())}
        token = jwt.encode(claims, self._secret, algorithm=JWT_ALGORITHM)
        return AdminToken(access_token=token, token_type="bearer", expires_at=expires_at, username=username)

    def verify(self, token: str | None) -> AdminMe:
        if not token:
            raise unauthorized()
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[JWT_ALGORITHM],
                options={"require": ["sub", "exp"], "verify_exp": False},
            )
        except jwt.PyJWTError as exc:
            raise unauthorized() from exc
        expires_at = datetime.fromtimestamp(claims["exp"], UTC)
        if expires_at <= self._clock() or claims["sub"] not in self._accounts:
            raise unauthorized()
        return AdminMe(username=claims["sub"], expires_at=expires_at)

    def _verify(self, password_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except InvalidHashError:
            logger.warning("ADMIN_ACCOUNTS contains an invalid argon2 hash")
            return False
        except VerificationError:
            return False

"""End-user accounts: username + argon2 password, HS256 JWT (PRD D21, D29; API_CONTRACT.md 7.1, 8.12-8.15)."""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import ApiError, ErrorCode
from app.core.security import Passwords, invalid_credentials, issue_token, rate_limited, read_token, unauthorized
from app.repositories import Repository
from app.repositories.records import UserRecord
from app.schemas.auth import AuthToken, LoginRequest, RegisterRequest, User
from app.services.rate_limit import InMemoryRateLimiter

logger = logging.getLogger(__name__)

MSG_USERNAME_TAKEN = "Tên đăng nhập đã có người dùng. Hãy chọn tên khác."


def to_user(record: UserRecord) -> User:
    return User(id=record.id, username=record.username, created_at=record.created_at)


class UserAuth:
    def __init__(
        self,
        repo: Repository,
        secret: str,
        ttl: timedelta,
        remember_ttl: timedelta,
        login_limiter: InMemoryRateLimiter,
        register_limiter: InMemoryRateLimiter,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repo = repo
        self._secret = secret
        self._ttl = ttl
        self._remember_ttl = remember_ttl
        self._login_limiter = login_limiter
        self._register_limiter = register_limiter
        self._clock = clock
        self._passwords = Passwords()

    async def register(self, request: RegisterRequest, client_ip: str) -> AuthToken:
        """`client_ip` only keys the in-memory counter; it is never stored or logged (contract 8.15)."""
        retry_after = self._register_limiter.hit(client_ip)
        if retry_after is not None:
            raise rate_limited(retry_after, f"Đăng ký quá nhiều lần. Vui lòng thử lại sau {retry_after} giây.")
        record = await self._repo.create_user(request.username, self._passwords.hash(request.password), self._clock())
        if record is None:
            raise ApiError(ErrorCode.USERNAME_TAKEN, MSG_USERNAME_TAKEN, 409)
        return self._token(record, remember=True)  # registering logs in as with `remember = true` (contract 7.1)

    async def login(self, request: LoginRequest) -> AuthToken:
        username = request.username.strip().lower()
        retry_after = self._login_limiter.hit(username)
        if retry_after is not None:
            raise rate_limited(retry_after, f"Đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {retry_after} giây.")
        record = await self._repo.get_user_by_username(username)
        if not self._passwords.verify(record.password_hash if record else None, request.password) or record is None:
            logger.info("User login failed")
            raise invalid_credentials()
        return self._token(record, remember=request.remember)

    async def verify(self, token: str | None) -> User:
        claims = read_token(self._secret, "user", token, self._clock())
        try:
            record = await self._repo.get_user(UUID(claims["sub"]))
        except ValueError as exc:
            raise unauthorized() from exc
        if record is None:
            raise unauthorized()
        return to_user(record)

    def _token(self, record: UserRecord, *, remember: bool) -> AuthToken:
        now = self._clock()
        expires_at = (now + (self._remember_ttl if remember else self._ttl)).replace(microsecond=0)
        token = issue_token(self._secret, "user", str(record.id), now, expires_at)
        return AuthToken(access_token=token, token_type="bearer", expires_at=expires_at, user=to_user(record))

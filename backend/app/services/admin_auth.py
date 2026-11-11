"""Read-only admin accounts from `ADMIN_ACCOUNTS` + HS256 JWT (PRD D16, 10.2; API_CONTRACT.md section 7)."""

import logging
import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.core.security import Passwords, invalid_credentials, issue_token, rate_limited, read_token, unauthorized
from app.schemas.admin import AdminMe, AdminToken
from app.services.rate_limit import InMemoryRateLimiter

logger = logging.getLogger(__name__)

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
        self._passwords = Passwords()

    def login(self, username: str, password: str) -> AdminToken:
        retry_after = self._limiter.hit(username)
        if retry_after is not None:
            raise rate_limited(retry_after, f"Đăng nhập sai quá nhiều lần. Vui lòng thử lại sau {retry_after} giây.")
        if not self._passwords.verify(self._accounts.get(username), password):
            logger.info("Admin login failed")
            raise invalid_credentials()
        now = self._clock()
        expires_at = (now + self._ttl).replace(microsecond=0)
        token = issue_token(self._secret, "admin", username, now, expires_at)
        return AdminToken(access_token=token, token_type="bearer", expires_at=expires_at, username=username)

    def verify(self, token: str | None) -> AdminMe:
        claims = read_token(self._secret, "admin", token, self._clock())
        if claims["sub"] not in self._accounts:
            raise unauthorized()
        return AdminMe(username=claims["sub"], expires_at=datetime.fromtimestamp(claims["exp"], UTC))

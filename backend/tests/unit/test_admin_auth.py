from datetime import UTC, datetime, timedelta

import pytest
from argon2 import PasswordHasher

from app.core.errors import ApiError
from app.services.admin_auth import AdminAuth, parse_admin_accounts
from app.services.rate_limit import InMemoryRateLimiter

HASH = PasswordHasher().hash("pw")  # contains commas: $argon2id$v=19$m=65536,t=3,p=4$...


def test_parse_accounts_with_commas_in_hashes() -> None:
    assert "," in HASH
    accounts = parse_admin_accounts(f"phuc:{HASH}, an:{HASH}")
    assert accounts == {"phuc": HASH, "an": HASH}


def test_parse_accounts_empty() -> None:
    assert parse_admin_accounts("") == {}
    assert parse_admin_accounts("  ") == {}


@pytest.mark.parametrize("raw", ["phuc", "phuc:plaintext", f":{HASH}"])
def test_parse_accounts_rejects_bad_entries(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_admin_accounts(raw)


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


async def test_token_expires_after_ttl() -> None:
    clock = Clock()
    auth = AdminAuth({"phuc": HASH}, "s" * 40, 8, InMemoryRateLimiter("5/minute"), clock=clock)
    token = await auth.login("phuc", "pw")
    assert token.expires_at == datetime(2026, 10, 1, 17, 0, tzinfo=UTC)
    clock.now += timedelta(hours=7, minutes=59)
    assert auth.verify(token.access_token).username == "phuc"
    clock.now += timedelta(minutes=1)
    with pytest.raises(ApiError) as exc:
        auth.verify(token.access_token)
    assert exc.value.code == "UNAUTHORIZED"

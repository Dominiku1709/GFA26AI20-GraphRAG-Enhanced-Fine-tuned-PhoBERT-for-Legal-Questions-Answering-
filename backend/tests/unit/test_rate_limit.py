import pytest

from app.core.config import parse_rate
from app.services.rate_limit import InMemoryRateLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_parse_rate() -> None:
    assert parse_rate("5/minute") == (5, 60)
    assert parse_rate("10/second") == (10, 1)
    for bad in ("5", "0/minute", "x/minute", "5/day"):
        with pytest.raises(ValueError):
            parse_rate(bad)


async def test_fixed_window() -> None:
    clock = FakeClock()
    limiter = InMemoryRateLimiter("2/minute", clock=clock)
    assert await limiter.hit("a") is None
    assert await limiter.hit("a") is None
    clock.now += 20
    assert await limiter.hit("a") == 40
    assert await limiter.hit("b") is None  # keys are independent
    clock.now += 40
    assert await limiter.hit("a") is None  # new window


async def test_retry_after_is_at_least_one_second() -> None:
    clock = FakeClock()
    limiter = InMemoryRateLimiter("1/minute", clock=clock)
    await limiter.hit("a")
    clock.now += 59.9
    assert await limiter.hit("a") == 1

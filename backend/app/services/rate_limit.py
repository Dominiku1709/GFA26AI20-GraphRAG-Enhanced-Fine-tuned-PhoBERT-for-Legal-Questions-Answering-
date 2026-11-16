"""Fixed-window rate limiters (PRD D29, 9.3). Redis in real mode; in-memory in mock mode and while Redis is down."""

import hashlib
import logging
import math
import time
from collections.abc import Callable
from typing import Protocol

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import parse_rate

logger = logging.getLogger(__name__)


class RateLimiter(Protocol):
    async def hit(self, key: str) -> int | None:
        """Count one attempt for `key`. Returns the `Retry-After` seconds when over the limit, else None."""
        ...


class InMemoryRateLimiter:
    def __init__(self, spec: str, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit, self.window = parse_rate(spec)
        self._clock = clock
        self._windows: dict[str, tuple[float, int]] = {}

    async def hit(self, key: str) -> int | None:
        now = self._clock()
        start, count = self._windows.get(key, (now, 0))
        if now - start >= self.window:
            start, count = now, 0
        if count >= self.limit:
            return max(1, math.ceil(start + self.window - now))
        self._windows[key] = (start, count + 1)
        return None


class RedisRateLimiter:
    """One counter per key with a TTL of one window. Redis errors fall back to a per-process counter, so a Redis
    outage neither blocks everyone nor removes the brute-force protection of the login endpoints."""

    def __init__(self, redis: Redis, spec: str, prefix: str, *, hash_keys: bool = False) -> None:
        self.limit, self.window = parse_rate(spec)
        self._redis = redis
        self._prefix = prefix
        self._hash_keys = hash_keys
        self._fallback = InMemoryRateLimiter(spec)

    async def hit(self, key: str) -> int | None:
        if self._hash_keys:  # the register limiter is keyed by IP: keep even the 60 s Redis key free of it
            key = hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]
        name = f"rl:{self._prefix}:{key}"
        try:
            async with self._redis.pipeline(transaction=True) as pipe:
                pipe.incr(name)
                pipe.expire(name, self.window, nx=True)
                pipe.ttl(name)
                count, _, ttl = await pipe.execute()
        except (RedisError, OSError) as exc:
            logger.warning("Rate limit counter unavailable (%s); using the in-process counter", type(exc).__name__)
            return await self._fallback.hit(key)
        if count > self.limit:
            return max(1, ttl if ttl > 0 else self.window)
        return None

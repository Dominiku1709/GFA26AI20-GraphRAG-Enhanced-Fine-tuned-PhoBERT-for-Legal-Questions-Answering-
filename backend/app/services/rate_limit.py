"""Fixed-window rate limiter. In-memory for mock mode; the Redis-backed version is S3 (task 3.2)."""

import math
import time
from collections.abc import Callable

from app.core.config import parse_rate


class InMemoryRateLimiter:
    def __init__(self, spec: str, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit, self.window = parse_rate(spec)
        self._clock = clock
        self._windows: dict[str, tuple[float, int]] = {}

    def hit(self, key: str) -> int | None:
        """Count one attempt for `key`. Returns the `Retry-After` seconds when over the limit, else None."""
        now = self._clock()
        start, count = self._windows.get(key, (now, 0))
        if now - start >= self.window:
            start, count = now, 0
        if count >= self.limit:
            return max(1, math.ceil(start + self.window - now))
        self._windows[key] = (start, count + 1)
        return None

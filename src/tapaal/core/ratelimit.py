"""In-memory per-source token-bucket rate limiter for public webhook ingestion.

Note on multi-worker deployments: buckets live in process memory, so running ``N`` Uvicorn
worker processes permits up to ``N * rps`` (and ``N * burst``) aggregate throughput across
the instance unless fronted by a shared reverse-proxy limiter.
"""

import math
import time
from collections import OrderedDict
from collections.abc import Callable
from functools import lru_cache

from tapaal.core.errors import RateLimitExceededError


class TokenBucketLimiter:
    """Bounded-memory LRU token-bucket limiter keyed by source slug."""

    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        max_buckets: int = 10_000,
    ) -> None:
        self.clock = clock
        self.max_buckets = max(1, max_buckets)
        self._buckets: OrderedDict[str, tuple[float, float]] = OrderedDict()

    def consume(self, key: str, *, rps: float, burst: int) -> None:
        """Consume 1 token for ``key`` or raise :class:`RateLimitExceededError`."""
        if rps <= 0:
            return

        capacity = float(max(1, burst))
        now = self.clock()
        entry = self._buckets.get(key)
        if entry is None:
            tokens = capacity
        else:
            prev_tokens, prev_time = entry
            elapsed = max(0.0, now - prev_time)
            tokens = min(capacity, prev_tokens + elapsed * rps)
            self._buckets.move_to_end(key)

        if tokens >= 1.0:
            self._buckets[key] = (tokens - 1.0, now)
            while len(self._buckets) > self.max_buckets:
                self._buckets.popitem(last=False)
            return

        self._buckets[key] = (tokens, now)
        while len(self._buckets) > self.max_buckets:
            self._buckets.popitem(last=False)
        retry_after = max(1, math.ceil((1.0 - tokens) / rps))
        raise RateLimitExceededError(retry_after_seconds=retry_after)

    def reset(self) -> None:
        self._buckets.clear()


@lru_cache
def get_ingest_limiter() -> TokenBucketLimiter:
    return TokenBucketLimiter()

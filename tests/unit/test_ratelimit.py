import pytest

from tapaal.core.errors import RateLimitExceededError
from tapaal.core.ratelimit import TokenBucketLimiter

pytestmark = pytest.mark.unit


def test_token_bucket_burst_refill_and_retry_after() -> None:
    now = 100.0
    limiter = TokenBucketLimiter(clock=lambda: now)

    # Burst of 2 at 0.5 RPS (1 token every 2 seconds)
    limiter.consume("github", rps=0.5, burst=2)
    limiter.consume("github", rps=0.5, burst=2)

    with pytest.raises(RateLimitExceededError) as exc_info:
        limiter.consume("github", rps=0.5, burst=2)
    assert exc_info.value.retry_after_seconds == 2

    # Independent bucket for another source is unaffected
    limiter.consume("stripe", rps=0.5, burst=2)

    # Advance 1.0s -> 0.5 tokens refilled (still < 1.0, needs 1.0s more)
    now += 1.0
    with pytest.raises(RateLimitExceededError) as exc_info:
        limiter.consume("github", rps=0.5, burst=2)
    assert exc_info.value.retry_after_seconds == 1

    # Advance another 1.0s -> 1.0 token available
    now += 1.0
    limiter.consume("github", rps=0.5, burst=2)


def test_zero_rps_disables_limiting_and_lru_evicts_oldest() -> None:
    now = 0.0
    limiter = TokenBucketLimiter(clock=lambda: now, max_buckets=2)

    for _ in range(10):
        limiter.consume("unlimited", rps=0.0, burst=1)

    limiter.consume("a", rps=0.1, burst=1)
    limiter.consume("b", rps=0.1, burst=1)
    # Adding "c" evicts "a" (max_buckets=2), so "a" gets a fresh bucket
    limiter.consume("c", rps=0.1, burst=1)
    limiter.consume("a", rps=0.1, burst=1)

"""Stripe webhooks: ``Stripe-Signature: t=<unix ts>,v1=<hex hmac of "{t}.{body}">``.

Docs: https://docs.stripe.com/webhooks#verify-manually
"""

import time
from collections.abc import Callable

from tapaal.models.event import SignatureStatus
from tapaal.signatures.base import constant_time_equals, hmac_sha256_hex

HEADER = "stripe-signature"
DEFAULT_TOLERANCE_SECONDS = 300


class StripeVerifier:
    def __init__(
        self,
        tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.tolerance_seconds = tolerance_seconds
        self.clock = clock

    def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
        raw = headers.get(HEADER)
        if not raw:
            return SignatureStatus.MISSING

        timestamp: str | None = None
        candidates: list[str] = []
        for part in raw.split(","):
            key, _, value = part.strip().partition("=")
            if key == "t":
                timestamp = value
            elif key == "v1":
                candidates.append(value)

        if timestamp is None or not timestamp.isdigit() or not candidates:
            return SignatureStatus.INVALID
        if abs(self.clock() - int(timestamp)) > self.tolerance_seconds:
            return SignatureStatus.INVALID  # replay protection

        expected = hmac_sha256_hex(secret, timestamp.encode() + b"." + body)
        if any(constant_time_equals(expected, c) for c in candidates):
            return SignatureStatus.VALID
        return SignatureStatus.INVALID

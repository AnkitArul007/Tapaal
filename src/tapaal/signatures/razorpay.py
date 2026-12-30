
"""Razorpay webhook signature verification.

The X-Razorpay-Signature header contains a hexadecimal HMAC-SHA256
digest of the raw webhook request body.

Docs: https://razorpay.com/docs/webhooks/validate-test/
"""

import re

from tapaal.models.event import SignatureStatus
from tapaal.signatures.base import constant_time_equals, hmac_sha256_hex

HEADER = "x-razorpay-signature"
SIGNATURE_PATTERN = re.compile(r"[0-9a-fA-F]{64}")


class RazorpayVerifier:
    def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
        received = headers.get(HEADER)

        if not received:
            return SignatureStatus.MISSING

        # A SHA-256 hexadecimal digest must contain exactly 64 hex characters.
        if SIGNATURE_PATTERN.fullmatch(received) is None:
            return SignatureStatus.INVALID

        expected = hmac_sha256_hex(secret, body)

        return (
            SignatureStatus.VALID
            if constant_time_equals(expected, received.lower())
            else SignatureStatus.INVALID
        )

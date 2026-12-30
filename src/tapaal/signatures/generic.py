"""Generic HMAC-SHA256: ``X-Signature: <hex hmac of raw body>`` (optional ``sha256=`` prefix)."""

from tapaal.models.event import SignatureStatus
from tapaal.signatures.base import constant_time_equals, hmac_sha256_hex

HEADER = "x-signature"


class HmacSha256Verifier:
    def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
        received = headers.get(HEADER)
        if not received:
            return SignatureStatus.MISSING
        received = received.removeprefix("sha256=")
        expected = hmac_sha256_hex(secret, body)
        return (
            SignatureStatus.VALID
            if constant_time_equals(expected, received)
            else SignatureStatus.INVALID
        )

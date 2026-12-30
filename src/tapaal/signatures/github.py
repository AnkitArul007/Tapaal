"""GitHub webhooks: ``X-Hub-Signature-256: sha256=<hex hmac of raw body>``.

Docs: https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries
"""

from tapaal.models.event import SignatureStatus
from tapaal.signatures.base import constant_time_equals, hmac_sha256_hex

HEADER = "x-hub-signature-256"
PREFIX = "sha256="


class GitHubVerifier:
    def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
        received = headers.get(HEADER)
        if not received:
            return SignatureStatus.MISSING
        if not received.startswith(PREFIX):
            return SignatureStatus.INVALID
        expected = PREFIX + hmac_sha256_hex(secret, body)
        return (
            SignatureStatus.VALID
            if constant_time_equals(expected, received)
            else SignatureStatus.INVALID
        )

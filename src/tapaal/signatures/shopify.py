
"""Shopify webhook signature verification.

Shopify uses Base64-encoded HMAC-SHA256 of the raw request body.

Docs: https://shopify.dev/docs/apps/build/webhooks/verify-deliveries
"""

import base64
import binascii
import hashlib
import hmac

from tapaal.models.event import SignatureStatus
from tapaal.signatures.base import constant_time_equals

HEADER = "x-shopify-hmac-sha256"


class ShopifyVerifier:
    def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
        received = headers.get(HEADER)

        if not received:
            return SignatureStatus.MISSING

        try:
            decoded = base64.b64decode(received, validate=True)
        except (binascii.Error, ValueError):
            return SignatureStatus.INVALID

        # HMAC-SHA256 produces exactly 32 bytes.
        if len(decoded) != hashlib.sha256().digest_size:
            return SignatureStatus.INVALID

        # Reject non-canonical Base64 representations.
        if base64.b64encode(decoded).decode("ascii") != received:
            return SignatureStatus.INVALID

        expected = base64.b64encode(
            hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
        ).decode("ascii")

        return (
            SignatureStatus.VALID
            if constant_time_equals(expected, received)
            else SignatureStatus.INVALID
        )

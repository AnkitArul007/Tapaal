"""Base protocol and helpers for signature verifiers."""

import hashlib
import hmac
from typing import Protocol

from tapaal.models.event import SignatureStatus


class SignatureVerifier(Protocol):
    def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
        """Return VALID, INVALID or MISSING. ``headers`` keys are lower-cased."""
        ...


def hmac_sha256_hex(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    """Always use this — never ``==`` — to compare signatures."""
    return hmac.compare_digest(a.encode(), b.encode())

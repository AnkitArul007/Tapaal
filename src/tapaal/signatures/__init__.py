"""Webhook signature verification.

Each provider implements :class:`SignatureVerifier`. To add a provider, follow
``skills/add-signature-provider/SKILL.md``.
"""

from tapaal.models.event import SignatureStatus
from tapaal.models.source import SignatureProvider
from tapaal.signatures.base import SignatureVerifier
from tapaal.signatures.generic import HmacSha256Verifier
from tapaal.signatures.github import GitHubVerifier
from tapaal.signatures.stripe import StripeVerifier
from tapaal.signatures.razorpay import RazorpayVerifier
from tapaal.signatures.shopify import ShopifyVerifier

VERIFIERS: dict[SignatureProvider, SignatureVerifier] = {
    SignatureProvider.GITHUB: GitHubVerifier(),
    SignatureProvider.STRIPE: StripeVerifier(),
    SignatureProvider.HMAC_SHA256: HmacSha256Verifier(),
}


def verify_signature(
    provider: SignatureProvider,
    secret: str | None,
    headers: dict[str, str],
    body: bytes,
) -> SignatureStatus:
    """Verify a request. ``headers`` must have lower-cased keys."""
    verifier = VERIFIERS.get(provider)
    if verifier is None or not secret:
        return SignatureStatus.NOT_CHECKED
    return verifier.verify(secret=secret, headers=headers, body=body)


__all__ = ["VERIFIERS", "SignatureVerifier", "verify_signature"]

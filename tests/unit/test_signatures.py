import hashlib
import hmac

import pytest
import base64

from tapaal.models.event import SignatureStatus
from tapaal.models.source import SignatureProvider
from tapaal.signatures import verify_signature
from tapaal.signatures.generic import HmacSha256Verifier
from tapaal.signatures.github import GitHubVerifier
from tapaal.signatures.stripe import StripeVerifier
from tapaal.signatures.shopify import ShopifyVerifier

pytestmark = pytest.mark.unit

SECRET = "whsec_test_secret"
BODY = b'{"hello":"world"}'


def sign(message: bytes, secret: str = SECRET) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()

def sign_base64(message: bytes, secret: str = SECRET) -> str:
    digest = hmac.new(secret.encode(), message, hashlib.sha256).digest()
    return base64.b64encode(digest).decode("ascii")


class TestGitHub:
    verifier = GitHubVerifier()

    def test_valid(self) -> None:
        headers = {"x-hub-signature-256": "sha256=" + sign(BODY)}
        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY) == SignatureStatus.VALID
        )

    def test_wrong_secret(self) -> None:
        headers = {"x-hub-signature-256": "sha256=" + sign(BODY, "other")}
        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.INVALID
        )

    def test_tampered_body(self) -> None:
        headers = {"x-hub-signature-256": "sha256=" + sign(BODY)}
        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=b"{}")
            == SignatureStatus.INVALID
        )

    def test_missing_prefix(self) -> None:
        headers = {"x-hub-signature-256": sign(BODY)}
        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.INVALID
        )

    def test_missing_header(self) -> None:
        assert self.verifier.verify(secret=SECRET, headers={}, body=BODY) == SignatureStatus.MISSING


class TestStripe:
    now = 1_800_000_000

    def verifier(self) -> StripeVerifier:
        return StripeVerifier(clock=lambda: self.now)

    def header(self, ts: int, sig: str) -> dict[str, str]:
        return {"stripe-signature": f"t={ts},v1={sig}"}

    def test_valid(self) -> None:
        sig = sign(f"{self.now}.".encode() + BODY)
        status = self.verifier().verify(
            secret=SECRET, headers=self.header(self.now, sig), body=BODY
        )
        assert status == SignatureStatus.VALID

    def test_valid_with_multiple_v1(self) -> None:
        sig = sign(f"{self.now}.".encode() + BODY)
        headers = {"stripe-signature": f"t={self.now},v1=deadbeef,v1={sig}"}
        assert (
            self.verifier().verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.VALID
        )

    def test_expired_timestamp(self) -> None:
        old = self.now - 301
        sig = sign(f"{old}.".encode() + BODY)
        status = self.verifier().verify(secret=SECRET, headers=self.header(old, sig), body=BODY)
        assert status == SignatureStatus.INVALID

    def test_bad_signature(self) -> None:
        status = self.verifier().verify(
            secret=SECRET, headers=self.header(self.now, "00" * 32), body=BODY
        )
        assert status == SignatureStatus.INVALID

    @pytest.mark.parametrize("raw", ["garbage", "t=abc,v1=00", "t=123", "v1=00"])
    def test_malformed_header(self, raw: str) -> None:
        headers = {"stripe-signature": raw}
        assert (
            self.verifier().verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.INVALID
        )

    def test_missing_header(self) -> None:
        assert (
            self.verifier().verify(secret=SECRET, headers={}, body=BODY) == SignatureStatus.MISSING
        )


class TestGenericHmac:
    verifier = HmacSha256Verifier()

    @pytest.mark.parametrize("prefix", ["", "sha256="])
    def test_valid(self, prefix: str) -> None:
        headers = {"x-signature": prefix + sign(BODY)}
        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY) == SignatureStatus.VALID
        )

    def test_invalid(self) -> None:
        headers = {"x-signature": "nope"}
        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.INVALID
        )

    def test_missing(self) -> None:
        assert self.verifier.verify(secret=SECRET, headers={}, body=BODY) == SignatureStatus.MISSING


class TestShopify:
    verifier = ShopifyVerifier()

    def test_valid(self) -> None:
        headers = {"x-shopify-hmac-sha256": sign_base64(BODY)}

        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.VALID
        )

    def test_wrong_secret(self) -> None:
        headers = {
            "x-shopify-hmac-sha256": sign_base64(BODY, "wrong-secret")
        }

        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.INVALID
        )

    def test_tampered_body(self) -> None:
        headers = {"x-shopify-hmac-sha256": sign_base64(BODY)}

        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=b'{"hello":"tampered"}')
            == SignatureStatus.INVALID
        )

    def test_missing_header(self) -> None:
        assert (
            self.verifier.verify(secret=SECRET, headers={}, body=BODY)
            == SignatureStatus.MISSING
        )

    @pytest.mark.parametrize(
        "signature",
        [
            "invalid",
            "not-base64!!!",
            "A" * 44,
            base64.b64encode(b"short").decode("ascii"),
            " " * 44,
            "",
        ],
    )
    def test_malformed_signature(self, signature: str) -> None:
        headers = {"x-shopify-hmac-sha256": signature}

        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=BODY)
            == SignatureStatus.INVALID
        )

    def test_valid_signature_uses_raw_body(self) -> None:
        raw_body = b'{ "hello" : "world" }'
        headers = {"x-shopify-hmac-sha256": sign_base64(raw_body)}

        assert (
            self.verifier.verify(secret=SECRET, headers=headers, body=raw_body)
            == SignatureStatus.VALID
        )


class TestDispatch:
    def test_no_provider_is_not_checked(self) -> None:
        status = verify_signature(SignatureProvider.NONE, SECRET, {}, BODY)
        assert status == SignatureStatus.NOT_CHECKED

    def test_provider_without_secret_is_not_checked(self) -> None:
        status = verify_signature(SignatureProvider.GITHUB, None, {}, BODY)
        assert status == SignatureStatus.NOT_CHECKED

    def test_dispatches_to_provider(self) -> None:
        headers = {"x-hub-signature-256": "sha256=" + sign(BODY)}
        status = verify_signature(SignatureProvider.GITHUB, SECRET, headers, BODY)
        assert status == SignatureStatus.VALID

    def test_dispatches_to_shopify(self) -> None:
    headers = {"x-shopify-hmac-sha256": sign_base64(BODY)}

    status = verify_signature(
        SignatureProvider.SHOPIFY,
        SECRET,
        headers,
        BODY,
    )

    assert status == SignatureStatus.VALID

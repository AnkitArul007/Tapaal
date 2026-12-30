"""Authenticated symmetric encryption at rest for webhook signing secrets.

Uses Fernet (AES-128-CBC + HMAC-SHA256) with ``MultiFernet`` for zero-downtime key rotation:
the first key in ``TAPAAL_ENCRYPTION_KEYS`` encrypts new values while all listed keys can decrypt.
"""

import base64
from collections.abc import Sequence

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import Text
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

from tapaal.core.errors import SecretDecryptionError

CIPHERTEXT_PREFIX = "enc:v1:"
_HKDF_INFO = b"tapaal-signing-secret-encryption-v1"


def generate_fernet_key() -> str:
    """Return a fresh URL-safe base64-encoded 32-byte Fernet key."""
    return Fernet.generate_key().decode("ascii")


def derive_fernet_key(material: str) -> bytes:
    """Derive a deterministic Fernet key from ``material`` (used as dev/test fallback only)."""
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_HKDF_INFO)
    return base64.urlsafe_b64encode(hkdf.derive(material.encode("utf-8")))


def parse_key_list(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def build_multi_fernet(keys: Sequence[str | bytes]) -> MultiFernet:
    if not keys:
        raise ValueError("At least one Fernet encryption key is required")
    fernets: list[Fernet] = []
    for idx, key in enumerate(keys):
        try:
            raw_key = key.encode("ascii") if isinstance(key, str) else key
            fernets.append(Fernet(raw_key))
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Invalid Fernet key at position {idx + 1} in TAPAAL_ENCRYPTION_KEYS"
            ) from None
            # Intentionally suppress ``exc`` chain details so raw key bytes never leak.
            _ = exc
    return MultiFernet(fernets)


def _active_cipher() -> MultiFernet:
    from tapaal.core.config import get_settings

    return get_settings().get_cipher()


def encrypt_secret(plaintext: str, *, cipher: MultiFernet | None = None) -> str:
    active = cipher or _active_cipher()
    token = active.encrypt(plaintext.encode("utf-8")).decode("ascii")
    return f"{CIPHERTEXT_PREFIX}{token}"


def decrypt_secret(stored: str, *, cipher: MultiFernet | None = None) -> str:
    if not stored.startswith(CIPHERTEXT_PREFIX):
        # Legacy plaintext value written prior to encryption-at-rest migration
        return stored

    token = stored.removeprefix(CIPHERTEXT_PREFIX)
    active = cipher or _active_cipher()
    try:
        return active.decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken:
        raise SecretDecryptionError(
            "Unable to decrypt stored signing secret with configured encryption keys"
        ) from None


def rotate_ciphertext(stored: str, *, cipher: MultiFernet | None = None) -> str:
    """Re-encrypt ``stored`` (legacy plaintext or older key) under the primary key."""
    active = cipher or _active_cipher()
    if not stored.startswith(CIPHERTEXT_PREFIX):
        return encrypt_secret(stored, cipher=active)

    token = stored.removeprefix(CIPHERTEXT_PREFIX)
    try:
        rotated = active.rotate(token.encode("ascii")).decode("ascii")
    except InvalidToken:
        raise SecretDecryptionError(
            "Unable to rotate signing secret with configured encryption keys"
        ) from None
    return f"{CIPHERTEXT_PREFIX}{rotated}"


class EncryptedString(TypeDecorator[str]):
    """Transparent SQLAlchemy column type storing Fernet ciphertext in ``TEXT``."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect: Dialect) -> str | None:
        del dialect
        if value is None:
            return None
        return encrypt_secret(value)

    def process_result_value(self, value: str | None, dialect: Dialect) -> str | None:
        del dialect
        if value is None:
            return None
        return decrypt_secret(value)

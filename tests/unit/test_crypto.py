import pytest
from pydantic import SecretStr, ValidationError

from tapaal.core.config import Environment, Settings
from tapaal.core.crypto import (
    CIPHERTEXT_PREFIX,
    build_multi_fernet,
    decrypt_secret,
    encrypt_secret,
    generate_fernet_key,
    rotate_ciphertext,
)
from tapaal.core.errors import SecretDecryptionError

pytestmark = pytest.mark.unit


def test_encrypt_decrypt_round_trip_uses_unique_iv() -> None:
    key = generate_fernet_key()
    cipher = build_multi_fernet([key])

    ct1 = encrypt_secret("whsec_super_secret", cipher=cipher)
    ct2 = encrypt_secret("whsec_super_secret", cipher=cipher)

    assert ct1.startswith(CIPHERTEXT_PREFIX)
    assert ct2.startswith(CIPHERTEXT_PREFIX)
    assert ct1 != ct2
    assert "whsec_super_secret" not in ct1
    assert decrypt_secret(ct1, cipher=cipher) == "whsec_super_secret"
    assert decrypt_secret(ct2, cipher=cipher) == "whsec_super_secret"


def test_key_rotation_decrypts_old_and_encrypts_with_primary() -> None:
    old_key = generate_fernet_key()
    new_key = generate_fernet_key()

    old_only = build_multi_fernet([old_key])
    new_only = build_multi_fernet([new_key])
    rotated_pair = build_multi_fernet([new_key, old_key])

    old_ciphertext = encrypt_secret("my-github-secret", cipher=old_only)

    # MultiFernet with [new_key, old_key] can still read old_ciphertext
    assert decrypt_secret(old_ciphertext, cipher=rotated_pair) == "my-github-secret"

    # New writes use primary (new_key), so new_only can read them immediately
    fresh_ciphertext = encrypt_secret("new-stripe-secret", cipher=rotated_pair)
    assert decrypt_secret(fresh_ciphertext, cipher=new_only) == "new-stripe-secret"

    # Rotating old_ciphertext and legacy plaintext re-encrypts both under new_key
    reencrypted = rotate_ciphertext(old_ciphertext, cipher=rotated_pair)
    assert decrypt_secret(reencrypted, cipher=new_only) == "my-github-secret"

    migrated_legacy = rotate_ciphertext("legacy-plaintext", cipher=rotated_pair)
    assert migrated_legacy.startswith(CIPHERTEXT_PREFIX)
    assert decrypt_secret(migrated_legacy, cipher=new_only) == "legacy-plaintext"


def test_legacy_unprefixed_plaintext_reads_transparently() -> None:
    cipher = build_multi_fernet([generate_fernet_key()])
    assert decrypt_secret("legacy_unencrypted_value", cipher=cipher) == "legacy_unencrypted_value"


def test_wrong_key_raises_safe_error_without_leaking_material() -> None:
    key_a = generate_fernet_key()
    key_b = generate_fernet_key()
    ct = encrypt_secret("top-secret-value", cipher=build_multi_fernet([key_a]))

    with pytest.raises(SecretDecryptionError) as exc_info:
        decrypt_secret(ct, cipher=build_multi_fernet([key_b]))

    msg = str(exc_info.value)
    assert "top-secret-value" not in msg
    assert key_a not in msg
    assert key_b not in msg


def test_invalid_fernet_key_rejected_without_echoing_key() -> None:
    bad_key = "not-a-valid-fernet-key-value"
    with pytest.raises(ValueError, match="Invalid Fernet key at position 1") as exc_info:
        build_multi_fernet([bad_key])
    assert bad_key not in str(exc_info.value)

    with pytest.raises(ValueError, match="At least one Fernet"):
        build_multi_fernet([])


def test_production_settings_require_explicit_encryption_keys() -> None:
    with pytest.raises(ValidationError, match="TAPAAL_ENCRYPTION_KEYS is required"):
        Settings(
            env=Environment.PRODUCTION,
            admin_api_key=SecretStr("prod-admin-key-0123456789"),
            encryption_keys=None,
        )

    k1 = generate_fernet_key()
    k2 = generate_fernet_key()
    settings = Settings(
        env=Environment.PRODUCTION,
        admin_api_key=SecretStr("prod-admin-key-0123456789"),
        encryption_keys=SecretStr(f"{k1}, {k2}"),
    )
    ct = encrypt_secret("prod-secret", cipher=settings.get_cipher())
    assert decrypt_secret(ct, cipher=build_multi_fernet([k1])) == "prod-secret"

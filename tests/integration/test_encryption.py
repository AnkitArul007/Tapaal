import hashlib
import hmac

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tapaal.core.config import get_settings
from tapaal.core.crypto import CIPHERTEXT_PREFIX, generate_fernet_key

pytestmark = pytest.mark.integration


async def test_signing_secret_stored_as_ciphertext_and_verifies_with_rotated_keys(
    anon_client: AsyncClient,
    client: AsyncClient,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key_v1 = generate_fernet_key()
    key_v2 = generate_fernet_key()
    settings = get_settings()
    monkeypatch.setattr(settings, "encryption_keys", SecretStr(key_v1))

    plaintext_secret = "whsec_live_very_sensitive_12345"
    create_resp = await client.post(
        "/api/v1/sources",
        json={
            "name": "Encrypted GitHub",
            "slug": "enc-gh",
            "signature_provider": "github",
            "signing_secret": plaintext_secret,
            "reject_invalid_signatures": True,
        },
    )
    assert create_resp.status_code == 201
    source_id = create_resp.json()["id"]
    assert "signing_secret" not in create_resp.json()
    assert plaintext_secret not in create_resp.text

    # Raw SQL check: database column stores Fernet ciphertext, never plaintext
    raw_rows = (await session.execute(text("SELECT signing_secret FROM sources"))).scalars().all()
    assert len(raw_rows) == 1
    raw_stored = raw_rows[0]
    assert isinstance(raw_stored, str)
    assert raw_stored.startswith(CIPHERTEXT_PREFIX)
    assert plaintext_secret not in raw_stored

    # Rotate keys: prepend key_v2 while keeping key_v1 for decryption
    monkeypatch.setattr(settings, "encryption_keys", SecretStr(f"{key_v2},{key_v1}"))

    body = b'{"ref":"refs/heads/main"}'
    sig = "sha256=" + hmac.new(plaintext_secret.encode(), body, hashlib.sha256).hexdigest()
    ingest_resp = await anon_client.post(
        "/in/enc-gh",
        content=body,
        headers={"X-Hub-Signature-256": sig},
    )
    assert ingest_resp.status_code == 202
    assert ingest_resp.json()["signature_status"] == "valid"

    # Ensure GET /api/v1/sources/{id} still never exposes secret or ciphertext
    read_resp = await client.get(f"/api/v1/sources/{source_id}")
    assert read_resp.status_code == 200
    assert read_resp.json()["has_signing_secret"] is True
    assert plaintext_secret not in read_resp.text
    assert CIPHERTEXT_PREFIX not in read_resp.text

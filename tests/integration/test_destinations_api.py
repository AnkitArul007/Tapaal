import uuid

import pytest
from httpx import AsyncClient

from tapaal.core.config import get_settings
from tests.conftest import MakeSource

pytestmark = pytest.mark.integration

VALID_PAYLOAD = {
    "url": "https://hooks.example.com/webhooks/orders",
    "description": "Order service production",
    "custom_headers": {"X-Service-Token": "tok_123"},
}


async def test_create_destination_with_defaults(
    client: AsyncClient, make_source: MakeSource
) -> None:
    source = await make_source(slug="orders")
    response = await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/in"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["source_id"] == str(source.id)
    assert body["url"] == "https://hooks.example.com/in"
    assert body["description"] is None
    assert body["custom_headers"] == {}
    assert body["timeout_seconds"] == 10
    assert body["max_attempts"] == 5
    assert body["is_active"] is True


async def test_list_get_update_delete_destination(
    client: AsyncClient, make_source: MakeSource
) -> None:
    source_a = await make_source(slug="source-a")
    source_b = await make_source(slug="source-b")

    created = (
        await client.post(f"/api/v1/sources/{source_a.id}/destinations", json=VALID_PAYLOAD)
    ).json()
    dest_id = created["id"]

    await client.post(
        f"/api/v1/sources/{source_b.id}/destinations",
        json={"url": "https://other.example.com/hook"},
    )

    listing = (await client.get(f"/api/v1/sources/{source_a.id}/destinations")).json()
    assert listing["total"] == 1
    assert listing["items"][0]["id"] == dest_id

    fetched = await client.get(f"/api/v1/destinations/{dest_id}")
    assert fetched.status_code == 200
    assert fetched.json()["custom_headers"] == {"X-Service-Token": "tok_123"}

    updated = await client.patch(
        f"/api/v1/destinations/{dest_id}",
        json={
            "url": "https://hooks2.example.com/webhooks",
            "timeout_seconds": 30,
            "max_attempts": 8,
            "is_active": False,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["url"] == "https://hooks2.example.com/webhooks"
    assert updated.json()["timeout_seconds"] == 30
    assert updated.json()["max_attempts"] == 8
    assert updated.json()["is_active"] is False

    assert (await client.delete(f"/api/v1/destinations/{dest_id}")).status_code == 204
    assert (await client.get(f"/api/v1/destinations/{dest_id}")).status_code == 404


async def test_deleting_source_cascades_to_destinations(
    client: AsyncClient, make_source: MakeSource
) -> None:
    source = await make_source(slug="ephemeral")
    created = (
        await client.post(f"/api/v1/sources/{source.id}/destinations", json=VALID_PAYLOAD)
    ).json()
    dest_id = created["id"]

    assert (await client.delete(f"/api/v1/sources/{source.id}")).status_code == 204
    assert (await client.get(f"/api/v1/destinations/{dest_id}")).status_code == 404


@pytest.mark.parametrize(
    "bad_url",
    [
        "ftp://hooks.example.com/in",
        "not-a-url",
        "https://user:pass@hooks.example.com/in",
        "http://localhost:3000/hook",
        "http://127.0.0.1:8000/hook",
        "http://10.0.0.5/hook",
        "http://169.254.169.254/latest/meta-data/",
    ],
)
async def test_rejects_invalid_or_ssrf_urls_on_create_and_update(
    client: AsyncClient, make_source: MakeSource, bad_url: str
) -> None:
    source = await make_source(slug="ssrf-check")
    create_resp = await client.post(
        f"/api/v1/sources/{source.id}/destinations", json={"url": bad_url}
    )
    assert create_resp.status_code == 422

    valid = (
        await client.post(f"/api/v1/sources/{source.id}/destinations", json=VALID_PAYLOAD)
    ).json()
    patch_resp = await client.patch(f"/api/v1/destinations/{valid['id']}", json={"url": bad_url})
    assert patch_resp.status_code == 422


async def test_allows_private_destinations_when_setting_enabled(
    client: AsyncClient, make_source: MakeSource, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "allow_private_destinations", True)
    source = await make_source(slug="local-dev")
    response = await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "http://localhost:3000/webhooks"},
    )
    assert response.status_code == 201
    assert response.json()["url"] == "http://localhost:3000/webhooks"


@pytest.mark.parametrize(
    "payload",
    [
        {"url": "https://hooks.example.com/in", "timeout_seconds": 0},
        {"url": "https://hooks.example.com/in", "timeout_seconds": 121},
        {"url": "https://hooks.example.com/in", "max_attempts": 0},
        {"url": "https://hooks.example.com/in", "max_attempts": 21},
        {"url": "https://hooks.example.com/in", "custom_headers": {"Bad Header": "v"}},
        {"url": "https://hooks.example.com/in", "custom_headers": {"X-Test": "line1\r\nEvil: 1"}},
        {
            "url": "https://hooks.example.com/in",
            "custom_headers": {f"X-H-{i}": "v" for i in range(51)},
        },
    ],
)
async def test_rejects_invalid_fields_and_headers(
    client: AsyncClient, make_source: MakeSource, payload: dict[str, object]
) -> None:
    source = await make_source(slug="validation")
    response = await client.post(f"/api/v1/sources/{source.id}/destinations", json=payload)
    assert response.status_code == 422


async def test_patch_rejects_explicit_null_for_non_nullable_field(
    client: AsyncClient, make_source: MakeSource
) -> None:
    source = await make_source(slug="patch-null")
    created = (
        await client.post(f"/api/v1/sources/{source.id}/destinations", json=VALID_PAYLOAD)
    ).json()
    response = await client.patch(f"/api/v1/destinations/{created['id']}", json={"url": None})
    assert response.status_code == 422


async def test_not_found_for_unknown_source_or_destination(client: AsyncClient) -> None:
    unknown_id = uuid.uuid4()
    assert (
        await client.post(f"/api/v1/sources/{unknown_id}/destinations", json=VALID_PAYLOAD)
    ).status_code == 404
    assert (await client.get(f"/api/v1/sources/{unknown_id}/destinations")).status_code == 404
    assert (await client.get(f"/api/v1/destinations/{unknown_id}")).status_code == 404
    assert (
        await client.patch(f"/api/v1/destinations/{unknown_id}", json={"is_active": False})
    ).status_code == 404
    assert (await client.delete(f"/api/v1/destinations/{unknown_id}")).status_code == 404


async def test_destinations_require_api_key(
    anon_client: AsyncClient, make_source: MakeSource
) -> None:
    source = await make_source(slug="auth-test")
    unknown_dest = uuid.uuid4()
    assert (
        await anon_client.post(f"/api/v1/sources/{source.id}/destinations", json=VALID_PAYLOAD)
    ).status_code == 401
    assert (await anon_client.get(f"/api/v1/sources/{source.id}/destinations")).status_code == 401
    assert (await anon_client.get(f"/api/v1/destinations/{unknown_dest}")).status_code == 401
    assert (
        await anon_client.patch(f"/api/v1/destinations/{unknown_dest}", json={"is_active": False})
    ).status_code == 401
    assert (await anon_client.delete(f"/api/v1/destinations/{unknown_dest}")).status_code == 401

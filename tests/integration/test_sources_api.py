import uuid

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration

PAYLOAD = {"name": "GitHub repo", "slug": "github-repo"}


async def test_create_source(client: AsyncClient) -> None:
    response = await client.post("/api/v1/sources", json=PAYLOAD)
    assert response.status_code == 201
    body = response.json()
    assert body["slug"] == "github-repo"
    assert body["ingest_path"] == "/in/github-repo"
    assert body["signature_provider"] == "none"
    assert body["is_active"] is True


async def test_secret_is_never_returned(client: AsyncClient) -> None:
    payload = PAYLOAD | {"signature_provider": "github", "signing_secret": "super-secret-value"}
    response = await client.post("/api/v1/sources", json=payload)
    assert response.status_code == 201
    assert "signing_secret" not in response.json()
    assert response.json()["has_signing_secret"] is True
    assert "super-secret-value" not in response.text


async def test_provider_requires_secret(client: AsyncClient) -> None:
    response = await client.post("/api/v1/sources", json=PAYLOAD | {"signature_provider": "github"})
    assert response.status_code == 422


@pytest.mark.parametrize("slug", ["Has Caps", "a", "under_score", "-leading", "trailing-"])
async def test_invalid_slug(client: AsyncClient, slug: str) -> None:
    response = await client.post("/api/v1/sources", json=PAYLOAD | {"slug": slug})
    assert response.status_code == 422


async def test_duplicate_slug_conflicts(client: AsyncClient) -> None:
    assert (await client.post("/api/v1/sources", json=PAYLOAD)).status_code == 201
    response = await client.post("/api/v1/sources", json=PAYLOAD)
    assert response.status_code == 409


async def test_list_get_update_delete(client: AsyncClient) -> None:
    created = (await client.post("/api/v1/sources", json=PAYLOAD)).json()
    source_id = created["id"]

    listing = (await client.get("/api/v1/sources")).json()
    assert listing["total"] == 1
    assert listing["items"][0]["id"] == source_id

    fetched = await client.get(f"/api/v1/sources/{source_id}")
    assert fetched.status_code == 200

    updated = await client.patch(f"/api/v1/sources/{source_id}", json={"name": "Renamed"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Renamed"

    assert (await client.delete(f"/api/v1/sources/{source_id}")).status_code == 204
    assert (await client.get(f"/api/v1/sources/{source_id}")).status_code == 404


async def test_not_found(client: AsyncClient) -> None:
    response = await client.get(f"/api/v1/sources/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.parametrize("key", [None, "wrong-key-wrong-key"])
async def test_requires_api_key(anon_client: AsyncClient, key: str | None) -> None:
    headers = {"X-API-Key": key} if key else {}
    response = await anon_client.get("/api/v1/sources", headers=headers)
    assert response.status_code == 401

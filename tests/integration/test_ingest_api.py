import hashlib
import hmac
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from tests.conftest import MakeSource

pytestmark = pytest.mark.integration

SECRET = "github-webhook-secret"
BODY = b'{"action":"opened"}'


def github_sig(body: bytes, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def test_ingest_and_read_back(
    anon_client: AsyncClient, client: AsyncClient, make_source: MakeSource
) -> None:
    source = await make_source(slug="plain")
    response = await anon_client.post(
        "/in/plain?attempt=1",
        content=BODY,
        headers={"Content-Type": "application/json", "X-Custom": "yes"},
    )
    assert response.status_code == 202
    assert response.json()["signature_status"] == "not_checked"
    event_id = response.json()["id"]

    event = (await client.get(f"/api/v1/events/{event_id}")).json()
    assert event["source_id"] == str(source.id)
    assert event["method"] == "POST"
    assert event["body"] == BODY.decode()
    assert event["headers"]["x-custom"] == "yes"
    assert event["query_params"] == {"attempt": "1"}
    assert event["content_type"] == "application/json"
    assert event["size_bytes"] == len(BODY)


async def test_list_events_filtered_by_source(
    anon_client: AsyncClient, client: AsyncClient, make_source: MakeSource
) -> None:
    a = await make_source(slug="source-a")
    await make_source(slug="source-b")
    await anon_client.post("/in/source-a", content=b"1")
    await anon_client.post("/in/source-a", content=b"2")
    await anon_client.post("/in/source-b", content=b"3")

    assert (await client.get("/api/v1/events")).json()["total"] == 3
    filtered = (await client.get("/api/v1/events", params={"source_id": str(a.id)})).json()
    assert filtered["total"] == 2
    assert all(e["source_id"] == str(a.id) for e in filtered["items"])


async def test_list_events_search_filters(
    anon_client: AsyncClient, client: AsyncClient, make_source: MakeSource
) -> None:
    await make_source(slug="search", signature_provider="github", signing_secret=SECRET)
    received_after = datetime.now(UTC) - timedelta(minutes=1)
    await anon_client.post(
        "/in/search",
        content=b"valid",
        headers={"X-Hub-Signature-256": github_sig(b"valid"), "X-Search-Key": "alpha"},
    )
    await anon_client.put(
        "/in/search",
        content=b"missing",
        headers={"X-Search-Key": "beta"},
    )
    await anon_client.post(
        "/in/search",
        content=b"invalid",
        headers={
            "X-Hub-Signature-256": github_sig(b"invalid", "wrong"),
            "X-Search-Key": "gamma",
        },
    )
    received_before = datetime.now(UTC) + timedelta(minutes=1)

    assert (
        await client.get(
            "/api/v1/events",
            params={"signature_status": "invalid"},
        )
    ).json()["total"] == 1
    assert (await client.get("/api/v1/events", params={"method": "put"})).json()["total"] == 1
    assert (
        await client.get(
            "/api/v1/events",
            params={"received_after": received_after.isoformat()},
        )
    ).json()["total"] == 3
    assert (
        await client.get(
            "/api/v1/events",
            params={"received_before": received_before.isoformat()},
        )
    ).json()["total"] == 3

    filtered = await client.get(
        "/api/v1/events",
        params={
            "signature_status": "valid",
            "method": "post",
            "received_after": received_after.isoformat(),
            "received_before": received_before.isoformat(),
            "header_key": "X-Search-Key",
            "header_value": "alpha",
        },
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1


async def test_list_events_rejects_invalid_filters(client: AsyncClient) -> None:
    reversed_range = await client.get(
        "/api/v1/events",
        params={
            "received_after": "2030-01-01T00:00:00Z",
            "received_before": "2000-01-01T00:00:00Z",
        },
    )
    assert reversed_range.status_code == 422

    incomplete_header = await client.get(
        "/api/v1/events",
        params={"header_key": "x-search-key"},
    )
    assert incomplete_header.status_code == 422


async def test_valid_github_signature(anon_client: AsyncClient, make_source: MakeSource) -> None:
    await make_source(slug="gh", signature_provider="github", signing_secret=SECRET)
    response = await anon_client.post(
        "/in/gh", content=BODY, headers={"X-Hub-Signature-256": github_sig(BODY)}
    )
    assert response.status_code == 202
    assert response.json()["signature_status"] == "valid"


async def test_invalid_signature_is_flagged_not_rejected_by_default(
    anon_client: AsyncClient, make_source: MakeSource
) -> None:
    await make_source(slug="gh", signature_provider="github", signing_secret=SECRET)
    response = await anon_client.post(
        "/in/gh", content=BODY, headers={"X-Hub-Signature-256": github_sig(BODY, "wrong")}
    )
    assert response.status_code == 202
    assert response.json()["signature_status"] == "invalid"


@pytest.mark.parametrize("signature", [None, "sha256=bad"])
async def test_strict_source_rejects_bad_signatures(
    anon_client: AsyncClient, client: AsyncClient, make_source: MakeSource, signature: str | None
) -> None:
    await make_source(
        slug="strict",
        signature_provider="github",
        signing_secret=SECRET,
        reject_invalid_signatures=True,
    )
    headers = {"X-Hub-Signature-256": signature} if signature else {}
    response = await anon_client.post("/in/strict", content=BODY, headers=headers)
    assert response.status_code == 401
    assert (await client.get("/api/v1/events")).json()["total"] == 0  # nothing stored


async def test_unknown_source_404(anon_client: AsyncClient) -> None:
    assert (await anon_client.post("/in/does-not-exist", content=b"x")).status_code == 404


async def test_inactive_source_404(anon_client: AsyncClient, make_source: MakeSource) -> None:
    await make_source(slug="off", is_active=False)
    assert (await anon_client.post("/in/off", content=b"x")).status_code == 404


async def test_payload_too_large(
    anon_client: AsyncClient, make_source: MakeSource, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tapaal.core.config import get_settings

    monkeypatch.setattr(get_settings(), "max_body_bytes", 10)
    await make_source(slug="small")
    response = await anon_client.post("/in/small", content=b"x" * 11)
    assert response.status_code == 413


async def test_get_ingest_not_allowed(anon_client: AsyncClient, make_source: MakeSource) -> None:
    await make_source(slug="plain")
    assert (await anon_client.get("/in/plain")).status_code == 405


async def test_event_not_found(client: AsyncClient) -> None:
    assert (await client.get(f"/api/v1/events/{uuid.uuid4()}")).status_code == 404


async def test_events_require_api_key(anon_client: AsyncClient) -> None:
    assert (await anon_client.get("/api/v1/events")).status_code == 401

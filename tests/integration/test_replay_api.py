import hashlib
import hmac
import uuid

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tapaal.services.worker import DeliveryWorker
from tests.conftest import MakeSource

pytestmark = pytest.mark.integration

BODY = b'{"event":"order.created"}'
SECRET = "replay-test-secret"


def github_sig(body: bytes, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def public_resolver(_host: str, _port: int) -> list[str]:
    return ["93.184.216.34"]


async def test_replay_all_active_destinations(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    source = await make_source(slug="replay-all")
    dest_1 = (
        await client.post(
            f"/api/v1/sources/{source.id}/destinations",
            json={"url": "https://hooks.example.com/one"},
        )
    ).json()
    dest_2 = (
        await client.post(
            f"/api/v1/sources/{source.id}/destinations",
            json={"url": "https://hooks.example.com/two"},
        )
    ).json()
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/inactive", "is_active": False},
    )

    event_id = (await anon_client.post("/in/replay-all", content=BODY)).json()["id"]

    # Process initial deliveries first
    delivered_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        delivered_urls.append(str(request.url))
        return httpx.Response(200)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_http:
        worker = DeliveryWorker(sessionmaker, http_client=mock_http, resolver=public_resolver)
        assert await worker.process_batch() == 2

    # Replay without request body -> queues fresh deliveries for both active destinations
    replay_resp = await client.post(f"/api/v1/events/{event_id}/replay")
    assert replay_resp.status_code == 202
    replay_body = replay_resp.json()
    assert replay_body["event_id"] == event_id
    assert len(replay_body["delivery_ids"]) == 2

    all_deliveries = (await client.get(f"/api/v1/events/{event_id}/deliveries")).json()
    assert all_deliveries["total"] == 4

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_http:
        worker = DeliveryWorker(sessionmaker, http_client=mock_http, resolver=public_resolver)
        assert await worker.process_batch() == 2

    assert len(delivered_urls) == 4
    replayed_dests = {
        (await client.get(f"/api/v1/deliveries/{did}")).json()["destination_id"]
        for did in replay_body["delivery_ids"]
    }
    assert replayed_dests == {dest_1["id"], dest_2["id"]}


async def test_replay_specific_destination_and_rejects_foreign_destination(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
) -> None:
    source_a = await make_source(slug="replay-a")
    source_b = await make_source(slug="replay-b")
    dest_a1 = (
        await client.post(
            f"/api/v1/sources/{source_a.id}/destinations",
            json={"url": "https://hooks.example.com/a1"},
        )
    ).json()
    await client.post(
        f"/api/v1/sources/{source_a.id}/destinations",
        json={"url": "https://hooks.example.com/a2"},
    )
    dest_b = (
        await client.post(
            f"/api/v1/sources/{source_b.id}/destinations",
            json={"url": "https://hooks.example.com/b1"},
        )
    ).json()

    event_id = (await anon_client.post("/in/replay-a", content=BODY)).json()["id"]

    # Single destination (with duplicate ID deduplicated)
    resp = await client.post(
        f"/api/v1/events/{event_id}/replay",
        json={"destination_ids": [dest_a1["id"], dest_a1["id"]]},
    )
    assert resp.status_code == 202
    assert len(resp.json()["delivery_ids"]) == 1

    # Destination belonging to another source -> 404
    foreign = await client.post(
        f"/api/v1/events/{event_id}/replay",
        json={"destination_ids": [dest_b["id"]]},
    )
    assert foreign.status_code == 404

    # Empty destination_ids list -> 422
    empty = await client.post(
        f"/api/v1/events/{event_id}/replay",
        json={"destination_ids": []},
    )
    assert empty.status_code == 422


async def test_replay_invalid_signature_requires_force_flag(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
) -> None:
    source = await make_source(
        slug="replay-sig",
        signature_provider="github",
        signing_secret=SECRET,
        reject_invalid_signatures=False,
    )
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/sig"},
    )

    event_id = (
        await anon_client.post(
            "/in/replay-sig",
            content=BODY,
            headers={"X-Hub-Signature-256": github_sig(BODY, "wrong-secret")},
        )
    ).json()["id"]

    blocked = await client.post(f"/api/v1/events/{event_id}/replay")
    assert blocked.status_code == 409

    forced = await client.post(f"/api/v1/events/{event_id}/replay", json={"force": True})
    assert forced.status_code == 202
    assert len(forced.json()["delivery_ids"]) == 1


async def test_replay_unknown_event_and_auth(anon_client: AsyncClient, client: AsyncClient) -> None:
    unknown = uuid.uuid4()
    assert (await client.post(f"/api/v1/events/{unknown}/replay")).status_code == 404
    assert (await anon_client.post(f"/api/v1/events/{unknown}/replay")).status_code == 401

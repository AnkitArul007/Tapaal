import asyncio
import hashlib
import hmac
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tapaal.services.worker import DeliveryWorker
from tests.conftest import MakeSource

pytestmark = pytest.mark.integration

BODY = b'{"event":"invoice.paid","amount":4900}'
SECRET = "github-signing-secret"


def github_sig(body: bytes, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def public_resolver(host: str, _port: int) -> list[str]:
    if host == "rebind.example.com":
        return ["169.254.169.254"]
    return ["93.184.216.34"]


async def test_ingest_enqueues_only_active_destinations_and_worker_delivers(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    source = await make_source(slug="billing")
    active_dest = (
        await client.post(
            f"/api/v1/sources/{source.id}/destinations",
            json={
                "url": "https://hooks.example.com/billing",
                "custom_headers": {"X-Target-Auth": "bearer-xyz"},
            },
        )
    ).json()
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://inactive.example.com/billing", "is_active": False},
    )

    ingest_resp = await anon_client.post(
        "/in/billing",
        content=BODY,
        headers={"Content-Type": "application/json", "X-Custom-Event": "invoice.paid"},
    )
    assert ingest_resp.status_code == 202
    event_id = ingest_resp.json()["id"]

    queued = (await client.get(f"/api/v1/events/{event_id}/deliveries")).json()
    assert queued["total"] == 1
    delivery_id = queued["items"][0]["id"]
    assert queued["items"][0]["destination_id"] == active_dest["id"]
    assert queued["items"][0]["status"] == "pending"
    assert queued["items"][0]["attempt"] == 0

    received_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        received_requests.append(request)
        return httpx.Response(200, json={"ok": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_http:
        worker = DeliveryWorker(sessionmaker, http_client=mock_http, resolver=public_resolver)
        processed = await worker.process_batch()
        assert processed == 1
        assert await worker.process_batch() == 0

    assert len(received_requests) == 1
    sent = received_requests[0]
    assert str(sent.url) == "https://hooks.example.com/billing"
    assert sent.content == BODY
    assert sent.headers["x-target-auth"] == "bearer-xyz"
    assert sent.headers["x-custom-event"] == "invoice.paid"
    assert sent.headers["x-tapaal-event-id"] == event_id
    assert sent.headers["x-tapaal-delivery-id"] == delivery_id
    assert sent.headers["x-tapaal-attempt"] == "1"

    delivered = (await client.get(f"/api/v1/deliveries/{delivery_id}")).json()
    assert delivered["status"] == "succeeded"
    assert delivered["attempt"] == 1
    assert delivered["last_status_code"] == 200
    assert delivered["last_error"] is None
    assert delivered["delivered_at"] is not None


async def test_skips_enqueueing_for_invalid_or_missing_signatures(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
) -> None:
    source = await make_source(
        slug="gh-hooks",
        signature_provider="github",
        signing_secret=SECRET,
        reject_invalid_signatures=False,
    )
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/gh"},
    )

    bad_resp = await anon_client.post(
        "/in/gh-hooks",
        content=BODY,
        headers={"X-Hub-Signature-256": github_sig(BODY, "wrong-secret")},
    )
    assert bad_resp.status_code == 202
    assert bad_resp.json()["signature_status"] == "invalid"
    bad_deliveries = (await client.get(f"/api/v1/events/{bad_resp.json()['id']}/deliveries")).json()
    assert bad_deliveries["total"] == 0

    missing_resp = await anon_client.post("/in/gh-hooks", content=BODY)
    assert missing_resp.status_code == 202
    assert missing_resp.json()["signature_status"] == "missing"
    missing_deliveries = (
        await client.get(f"/api/v1/events/{missing_resp.json()['id']}/deliveries")
    ).json()
    assert missing_deliveries["total"] == 0

    good_resp = await anon_client.post(
        "/in/gh-hooks",
        content=BODY,
        headers={"X-Hub-Signature-256": github_sig(BODY)},
    )
    assert good_resp.status_code == 202
    assert good_resp.json()["signature_status"] == "valid"
    good_deliveries = (
        await client.get(f"/api/v1/events/{good_resp.json()['id']}/deliveries")
    ).json()
    assert good_deliveries["total"] == 1


async def test_500_retries_with_backoff_then_succeeds(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    now = datetime(2026, 12, 30, 12, 0, 0, tzinfo=UTC)
    source = await make_source(slug="retry-ok")
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/flaky", "max_attempts": 3},
    )

    # Create event while DB uses current time, then advance worker clock at/after now + 1 day
    current = datetime.now(UTC)
    now = current + timedelta(seconds=5)

    event_id = (await anon_client.post("/in/retry-ok", content=BODY)).json()["id"]
    delivery_id = (await client.get(f"/api/v1/events/{event_id}/deliveries")).json()["items"][0][
        "id"
    ]

    attempts_seen: list[str] = []

    def flaky_handler(request: httpx.Request) -> httpx.Response:
        attempts_seen.append(request.headers["x-tapaal-attempt"])
        if len(attempts_seen) == 1:
            return httpx.Response(500, text="internal error")
        return httpx.Response(204)

    async with httpx.AsyncClient(transport=httpx.MockTransport(flaky_handler)) as mock_http:
        worker = DeliveryWorker(
            sessionmaker,
            http_client=mock_http,
            resolver=public_resolver,
            clock=lambda: now,
            jitter_fn=lambda _low, high: high,  # deterministic 2.0s backoff after attempt 1
        )
        assert await worker.process_batch() == 1

        after_first = (await client.get(f"/api/v1/deliveries/{delivery_id}")).json()
        assert after_first["status"] == "pending"
        assert after_first["attempt"] == 1
        assert after_first["last_status_code"] == 500
        assert after_first["last_error"] == "HTTP 500"

        # Before backoff elapses, nothing is claimed
        assert await worker.process_batch() == 0

        # Advance clock past the 2.0s backoff window
        now = now + timedelta(seconds=2.5)
        assert await worker.process_batch() == 1

    assert attempts_seen == ["1", "2"]
    final = (await client.get(f"/api/v1/deliveries/{delivery_id}")).json()
    assert final["status"] == "succeeded"
    assert final["attempt"] == 2
    assert final["last_status_code"] == 204
    assert final["last_error"] is None


async def test_marks_failed_after_reaching_max_attempts(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    source = await make_source(slug="always-down")
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/down", "max_attempts": 2},
    )
    event_id = (await anon_client.post("/in/always-down", content=BODY)).json()["id"]
    delivery_id = (await client.get(f"/api/v1/events/{event_id}/deliveries")).json()["items"][0][
        "id"
    ]

    now = datetime.now(UTC) + timedelta(seconds=5)
    calls = 0

    def failing_handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectTimeout("timed out", request=request)
        return httpx.Response(503, text="unavailable")

    async with httpx.AsyncClient(transport=httpx.MockTransport(failing_handler)) as mock_http:
        worker = DeliveryWorker(
            sessionmaker,
            http_client=mock_http,
            resolver=public_resolver,
            clock=lambda: now,
            jitter_fn=lambda _low, high: high,
        )
        assert await worker.process_batch() == 1
        mid = (await client.get(f"/api/v1/deliveries/{delivery_id}")).json()
        assert mid["status"] == "pending"
        assert mid["attempt"] == 1
        assert "ConnectTimeout" in mid["last_error"]

        now = now + timedelta(seconds=10)
        assert await worker.process_batch() == 1

        final = (await client.get(f"/api/v1/deliveries/{delivery_id}")).json()
        assert final["status"] == "failed"
        assert final["attempt"] == 2
        assert final["last_status_code"] == 503
        assert final["last_error"] == "HTTP 503"

        # Terminal failed deliveries are not retried automatically
        now = now + timedelta(hours=2)
        assert await worker.process_batch() == 0


async def test_blocks_dns_rebinding_and_redirects_to_private_ranges(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    source = await make_source(slug="ssrf-runtime")
    rebind_dest = (
        await client.post(
            f"/api/v1/sources/{source.id}/destinations",
            json={"url": "https://rebind.example.com/hook", "max_attempts": 3},
        )
    ).json()
    redirect_dest = (
        await client.post(
            f"/api/v1/sources/{source.id}/destinations",
            json={"url": "https://hooks.example.com/redirect", "max_attempts": 1},
        )
    ).json()

    event_id = (await anon_client.post("/in/ssrf-runtime", content=BODY)).json()["id"]

    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        return httpx.Response(302, headers={"Location": "http://169.254.169.254/latest/meta-data/"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_http:
        worker = DeliveryWorker(sessionmaker, http_client=mock_http, resolver=public_resolver)
        assert await worker.process_batch() == 2

    # DNS-rebound host never even hit the HTTP transport, and redirect target was never followed
    assert requested_urls == ["https://hooks.example.com/redirect"]

    deliveries = (await client.get(f"/api/v1/events/{event_id}/deliveries")).json()["items"]
    by_dest = {d["destination_id"]: d for d in deliveries}

    assert by_dest[rebind_dest["id"]]["status"] == "failed"
    assert "SSRF blocked" in by_dest[rebind_dest["id"]]["last_error"]

    assert by_dest[redirect_dest["id"]]["status"] == "failed"
    assert by_dest[redirect_dest["id"]]["last_status_code"] == 302
    assert "redirects disabled" in by_dest[redirect_dest["id"]]["last_error"]


async def test_run_forever_processes_and_stops_cleanly(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    source = await make_source(slug="loop-test")
    await client.post(
        f"/api/v1/sources/{source.id}/destinations",
        json={"url": "https://hooks.example.com/loop"},
    )
    event_id = (await anon_client.post("/in/loop-test", content=BODY)).json()["id"]

    stop_event = asyncio.Event()

    def handler(_request: httpx.Request) -> httpx.Response:
        stop_event.set()
        return httpx.Response(200)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock_http:
        worker = DeliveryWorker(
            sessionmaker,
            http_client=mock_http,
            resolver=public_resolver,
            poll_seconds=0.05,
        )
        await asyncio.wait_for(worker.run_forever(stop_event), timeout=3.0)

    deliveries = (await client.get(f"/api/v1/events/{event_id}/deliveries")).json()["items"]
    assert deliveries[0]["status"] == "succeeded"


async def test_deliveries_not_found_and_auth(anon_client: AsyncClient, client: AsyncClient) -> None:
    unknown = uuid.uuid4()
    assert (await client.get(f"/api/v1/events/{unknown}/deliveries")).status_code == 404
    assert (await client.get(f"/api/v1/deliveries/{unknown}")).status_code == 404

    assert (await anon_client.get(f"/api/v1/events/{unknown}/deliveries")).status_code == 401
    assert (await anon_client.get(f"/api/v1/deliveries/{unknown}")).status_code == 401

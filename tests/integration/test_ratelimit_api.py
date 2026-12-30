import pytest
from httpx import AsyncClient

from tapaal.core.config import get_settings
from tests.conftest import MakeSource

pytestmark = pytest.mark.integration


async def test_ingest_rate_limit_returns_429_with_retry_after_and_isolates_sources(
    anon_client: AsyncClient,
    client: AsyncClient,
    make_source: MakeSource,
) -> None:
    await make_source(slug="throttled", ingest_rps=0.5, ingest_burst=2)
    await make_source(slug="other-source", ingest_rps=10.0, ingest_burst=5)

    assert (await anon_client.post("/in/throttled", content=b"1")).status_code == 202
    assert (await anon_client.post("/in/throttled", content=b"2")).status_code == 202

    throttled = await anon_client.post("/in/throttled", content=b"3")
    assert throttled.status_code == 429
    assert int(throttled.headers["Retry-After"]) >= 1

    # Throttled request was rejected before persisting to the database
    events = (await client.get("/api/v1/events")).json()
    assert events["total"] == 2

    # Other source is completely unaffected
    assert (await anon_client.post("/in/other-source", content=b"ok")).status_code == 202


async def test_source_zero_rps_override_bypasses_global_limit(
    anon_client: AsyncClient,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "ingest_rps", 0.1)
    monkeypatch.setattr(settings, "ingest_burst", 1)

    created = await client.post(
        "/api/v1/sources",
        json={"name": "VIP webhook", "slug": "vip-hook", "ingest_rps": 0.0, "ingest_burst": 1},
    )
    assert created.status_code == 201
    assert created.json()["ingest_rps"] == 0.0

    for _ in range(4):
        assert (await anon_client.post("/in/vip-hook", content=b"event")).status_code == 202

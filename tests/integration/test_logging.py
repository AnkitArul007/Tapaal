"""Request correlation through the complete HTTP stack."""

import asyncio
import json
import logging
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from tapaal.core.logging import RequestFormatter, request_id
from tapaal.main import TapaalApp

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("value", [None, "", "a" * 65, "bad id", "a/b", "bad" + chr(10)])
async def test_invalid_or_absent_id_generates_uuid(
    anon_client: AsyncClient, value: str | None
) -> None:
    headers = {} if value is None else {"X-Request-ID": value}
    response = await anon_client.get("/api/v1/sources", headers=headers)
    assert response.status_code == 401
    assert UUID(response.headers["x-request-id"]).version == 4
    assert request_id.get() is None


async def test_duplicate_ids_are_replaced(anon_client: AsyncClient) -> None:
    response = await anon_client.get(
        "/health", headers=[("x-request-id", "a"), ("x-request-id", "b")]
    )
    assert UUID(response.headers["x-request-id"]).version == 4


async def test_concurrent_requests_have_safe_correlated_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = TapaalApp()

    @app.post("/probe")
    async def probe() -> None:
        await asyncio.sleep(0)
        logging.getLogger("probe").info("inside request")

    caplog.handler.setFormatter(RequestFormatter("json"))
    caplog.set_level(logging.INFO)
    ids = ["abc.D-1_2:3", "a" * 64]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(
            *(
                client.post(
                    "/probe?secret=hidden-query",
                    headers={
                        "X-Request-ID": value,
                        "X-API-Key": "hidden-key",
                        "Authorization": "hidden-token",
                    },
                    json={"signing_secret": "hidden-secret"},
                )
                for value in ids
            )
        )
    assert [r.headers["X-Request-ID"] for r in responses] == ids
    assert "hidden" not in caplog.text
    records = [json.loads(line) for line in caplog.text.splitlines()]
    for value in ids:
        assert [r["message"] for r in records if r["request_id"] == value] == [
            "inside request",
            "POST /probe 200",
        ]
    assert request_id.get() is None


async def test_unhandled_error_retains_id_and_restores_context() -> None:
    app = TapaalApp()

    @app.get("/error")
    async def fail() -> None:
        raise RuntimeError

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/error", headers={"X-Request-ID": "test-id"})
    assert response.status_code == 500
    assert response.headers["x-request-id"] == "test-id"
    assert request_id.get() is None

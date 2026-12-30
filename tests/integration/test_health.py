import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_health(anon_client: AsyncClient) -> None:
    response = await anon_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_ready(anon_client: AsyncClient) -> None:
    response = await anon_client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}

"""Shared test fixtures.

By default tests run against in-memory SQLite. Set TAPAAL_TEST_DATABASE_URL to run
against PostgreSQL (CI does both).
"""

import os

TEST_ADMIN_KEY = "test-admin-key-0123456789"
os.environ.setdefault("TAPAAL_ENV", "test")
os.environ["TAPAAL_ADMIN_API_KEY"] = TEST_ADMIN_KEY

from collections.abc import AsyncIterator, Awaitable, Callable  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool  # noqa: E402

import tapaal.models  # noqa: E402, F401
from tapaal.core.ratelimit import get_ingest_limiter  # noqa: E402
from tapaal.db.base import Base  # noqa: E402
from tapaal.db.session import get_session  # noqa: E402
from tapaal.main import app  # noqa: E402
from tapaal.models.source import Source  # noqa: E402

TEST_DATABASE_URL = os.environ.get("TAPAAL_TEST_DATABASE_URL")


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    if TEST_DATABASE_URL:
        eng = create_async_engine(TEST_DATABASE_URL)
    else:
        eng = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(eng.sync_engine, "connect")
        def _enable_sqlite_fks(dbapi_conn: Any, _: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await eng.dispose()


@pytest.fixture
def sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
async def session(sessionmaker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as s:
        yield s


@pytest.fixture
async def _override_db(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[None]:
    async def _get_session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as s:
            yield s

    app.dependency_overrides[get_session] = _get_session
    get_ingest_limiter().reset()
    yield
    get_ingest_limiter().reset()
    app.dependency_overrides.clear()


@pytest.fixture
async def anon_client(_override_db: None) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
async def client(_override_db: None) -> AsyncIterator[AsyncClient]:
    headers = {"X-API-Key": TEST_ADMIN_KEY}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test", headers=headers
    ) as c:
        yield c


MakeSource = Callable[..., Awaitable[Source]]


@pytest.fixture
def make_source(session: AsyncSession) -> MakeSource:
    async def _make(**overrides: Any) -> Source:
        values: dict[str, Any] = {"name": "Test source", "slug": "test-source"} | overrides
        source = Source(**values)
        session.add(source)
        await session.commit()
        await session.refresh(source)
        return source

    return _make

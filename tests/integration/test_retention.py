from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tapaal.cli import build_parser, run_prune
from tapaal.models.delivery import Delivery, DeliveryStatus
from tapaal.models.destination import Destination
from tapaal.models.event import Event
from tapaal.services.retention import build_prune_batch_stmt, prune_expired_events
from tests.conftest import MakeSource

pytestmark = pytest.mark.integration


def test_prune_batch_sql_uses_subquery_limit() -> None:
    cutoff = datetime(2026, 12, 1, tzinfo=UTC)
    stmt = build_prune_batch_stmt(Event.received_at < cutoff, batch_size=1000)
    compiled = str(stmt.compile(dialect=postgresql.dialect()))
    assert "DELETE FROM events WHERE events.id IN (SELECT events.id" in compiled
    assert "LIMIT" in compiled


async def test_prune_respects_global_default_per_source_override_and_batches(
    client: AsyncClient,
    make_source: MakeSource,
    session: AsyncSession,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    now = datetime(2026, 12, 30, 12, 0, 0, tzinfo=UTC)

    # Source A inherits global default (30 days)
    src_default = await make_source(slug="ret-default", retention_days=None)
    # Source B overrides to 7 days
    src_short = await make_source(slug="ret-short", retention_days=7)
    # Source C disables pruning (0 days)
    src_forever = await make_source(slug="ret-forever", retention_days=0)

    dest = Destination(source_id=src_short.id, url="https://hooks.example.com/short")
    session.add(dest)
    await session.flush()

    old_default_1 = Event(
        source_id=src_default.id, method="POST", body=b"old1", received_at=now - timedelta(days=31)
    )
    old_default_2 = Event(
        source_id=src_default.id, method="POST", body=b"old2", received_at=now - timedelta(days=45)
    )
    fresh_default = Event(
        source_id=src_default.id,
        method="POST",
        body=b"fresh",
        received_at=now - timedelta(days=29),
    )

    old_short = Event(
        source_id=src_short.id,
        method="POST",
        body=b"short-old",
        received_at=now - timedelta(days=8),
    )
    fresh_short = Event(
        source_id=src_short.id,
        method="POST",
        body=b"short-fresh",
        received_at=now - timedelta(days=6),
    )

    ancient_forever = Event(
        source_id=src_forever.id,
        method="POST",
        body=b"keep-forever",
        received_at=now - timedelta(days=400),
    )

    session.add_all(
        [old_default_1, old_default_2, fresh_default, old_short, fresh_short, ancient_forever]
    )
    await session.flush()
    session.add(
        Delivery(
            event_id=old_short.id,
            destination_id=dest.id,
            status=DeliveryStatus.SUCCEEDED,
        )
    )
    await session.commit()

    # Batch size of 2 forces multiple batch DELETE queries across 3 expired events
    deleted = await prune_expired_events(
        session,
        default_retention_days=30,
        batch_size=2,
        now=now,
    )
    assert deleted == 3

    remaining_bodies = set((await session.scalars(select(Event.body))).all())
    assert remaining_bodies == {b"fresh", b"short-fresh", b"keep-forever"}

    # Cascaded delivery for pruned event is also removed
    remaining_deliveries = (await session.scalars(select(Delivery))).all()
    assert remaining_deliveries == []

    # Verify Source API exposes and updates retention_days
    resp = await client.patch(
        f"/api/v1/sources/{src_default.id}",
        json={"retention_days": 14},
    )
    assert resp.status_code == 200
    assert resp.json()["retention_days"] == 14


async def test_cli_run_prune_and_global_zero_disables_default(
    make_source: MakeSource,
    session: AsyncSession,
    sessionmaker: async_sessionmaker[AsyncSession],
) -> None:
    parser = build_parser()
    parsed = parser.parse_args(["prune", "--batch-size", "250"])
    assert parsed.command == "prune"
    assert parsed.batch_size == 250

    src = await make_source(slug="cli-prune", retention_days=None)
    session.add(
        Event(
            source_id=src.id,
            method="POST",
            body=b"expired",
            received_at=datetime.now(UTC) - timedelta(days=90),
        )
    )
    await session.commit()

    # Global 0 disables pruning when source.retention_days is None
    assert (
        await run_prune(
            batch_size=10,
            sessionmaker=sessionmaker,
            default_retention_days=0,
        )
        == 0
    )

    # Global 30 prunes the 90-day-old event
    assert (
        await run_prune(
            batch_size=10,
            sessionmaker=sessionmaker,
            default_retention_days=30,
        )
        == 1
    )

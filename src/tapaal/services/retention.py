"""Event retention and lock-friendly batch pruning."""

from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, Delete, and_, delete, or_, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from tapaal.db.base import utcnow
from tapaal.models.event import Event
from tapaal.models.source import Source

DEFAULT_PRUNE_BATCH_SIZE = 1000


def build_prune_batch_stmt(
    expired_condition: ColumnElement[bool],
    *,
    batch_size: int = DEFAULT_PRUNE_BATCH_SIZE,
) -> Delete:
    """Build ``DELETE FROM events WHERE id IN (SELECT id FROM events WHERE ... LIMIT N)``."""
    subquery = select(Event.id).where(expired_condition).limit(batch_size)
    return delete(Event).where(Event.id.in_(subquery))


async def prune_expired_events(
    session: AsyncSession,
    *,
    default_retention_days: int,
    batch_size: int = DEFAULT_PRUNE_BATCH_SIZE,
    now: datetime | None = None,
) -> int:
    """Delete expired events in bounded batches and return total rows pruned."""
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")

    ref_now = now or utcnow()
    rows = (await session.execute(select(Source.id, Source.retention_days))).all()

    clauses: list[ColumnElement[bool]] = []
    for source_id, source_days in rows:
        effective_days = source_days if source_days is not None else default_retention_days
        if effective_days > 0:
            cutoff = ref_now - timedelta(days=effective_days)
            clauses.append(and_(Event.source_id == source_id, Event.received_at < cutoff))

    if not clauses:
        return 0

    expired_condition = or_(*clauses)
    stmt = build_prune_batch_stmt(expired_condition, batch_size=batch_size)

    total_deleted = 0
    while True:
        result = await session.execute(stmt)
        await session.commit()
        cursor_result: CursorResult[tuple[object, ...]] | object = result
        rowcount = getattr(cursor_result, "rowcount", 0)
        deleted = int(rowcount) if isinstance(rowcount, int) and rowcount > 0 else 0
        total_deleted += deleted
        if deleted < batch_size:
            break

    return total_deleted

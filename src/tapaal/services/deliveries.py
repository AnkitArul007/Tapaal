"""Business logic for enqueueing and querying Deliveries."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tapaal.core.errors import ConflictError, NotFoundError
from tapaal.models.delivery import Delivery, DeliveryStatus
from tapaal.models.destination import Destination
from tapaal.models.event import Event, SignatureStatus

ELIGIBLE_SIGNATURE_STATUSES = frozenset({SignatureStatus.NOT_CHECKED, SignatureStatus.VALID})


async def stage_deliveries_for_event(session: AsyncSession, event: Event) -> list[Delivery]:
    """Stage ``pending`` deliveries on ``session`` for active destinations without committing.

    Per ADR 0004, events with ``invalid`` or ``missing`` signatures are stored for debugging
    but never automatically queued for forwarding.
    """
    if event.signature_status not in ELIGIBLE_SIGNATURE_STATUSES:
        return []

    dest_ids = list(
        await session.scalars(
            select(Destination.id).where(
                Destination.source_id == event.source_id,
                Destination.is_active.is_(True),
            )
        )
    )
    deliveries = [
        Delivery(
            event_id=event.id,
            destination_id=dest_id,
            status=DeliveryStatus.PENDING,
        )
        for dest_id in dest_ids
    ]
    session.add_all(deliveries)
    return deliveries


async def list_event_deliveries(
    session: AsyncSession,
    event_id: uuid.UUID,
    *,
    limit: int,
    offset: int,
) -> tuple[list[Delivery], int]:
    event = await session.get(Event, event_id)
    if event is None:
        raise NotFoundError("Event", event_id)

    filters = [Delivery.event_id == event_id]
    total = await session.scalar(select(func.count()).select_from(Delivery).where(*filters)) or 0
    result = await session.scalars(
        select(Delivery)
        .where(*filters)
        .order_by(Delivery.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result), total


async def get_delivery(session: AsyncSession, delivery_id: uuid.UUID) -> Delivery:
    delivery = await session.get(Delivery, delivery_id)
    if delivery is None:
        raise NotFoundError("Delivery", delivery_id)
    return delivery


async def replay_event(
    session: AsyncSession,
    event_id: uuid.UUID,
    *,
    destination_ids: list[uuid.UUID] | None = None,
    force: bool = False,
) -> list[Delivery]:
    """Enqueue fresh ``pending`` deliveries for a stored event."""
    event = await session.get(Event, event_id)
    if event is None:
        raise NotFoundError("Event", event_id)

    if event.signature_status not in ELIGIBLE_SIGNATURE_STATUSES and not force:
        raise ConflictError(
            f"Cannot replay event with signature_status='{event.signature_status}' "
            "unless force=true"
        )

    if destination_ids is None:
        target_ids = list(
            await session.scalars(
                select(Destination.id).where(
                    Destination.source_id == event.source_id,
                    Destination.is_active.is_(True),
                )
            )
        )
    else:
        unique_requested = list(dict.fromkeys(destination_ids))
        existing_ids = set(
            await session.scalars(
                select(Destination.id).where(
                    Destination.source_id == event.source_id,
                    Destination.id.in_(unique_requested),
                )
            )
        )
        for req_id in unique_requested:
            if req_id not in existing_ids:
                raise NotFoundError("Destination", req_id)
        target_ids = unique_requested

    deliveries = [
        Delivery(
            id=uuid.uuid4(),
            event_id=event.id,
            destination_id=dest_id,
            status=DeliveryStatus.PENDING,
        )
        for dest_id in target_ids
    ]
    session.add_all(deliveries)
    await session.commit()
    return deliveries

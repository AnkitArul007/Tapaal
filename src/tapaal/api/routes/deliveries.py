"""Management API for Deliveries (requires ``X-API-Key``)."""

import uuid

from fastapi import APIRouter

from tapaal.api.deps import LimitQuery, OffsetQuery, SessionDep
from tapaal.models.delivery import Delivery
from tapaal.schemas.common import Page
from tapaal.schemas.delivery import DeliveryRead
from tapaal.services import deliveries as service

router = APIRouter(tags=["deliveries"])


def to_read(delivery: Delivery) -> DeliveryRead:
    return DeliveryRead(
        id=delivery.id,
        event_id=delivery.event_id,
        destination_id=delivery.destination_id,
        status=delivery.status,
        attempt=delivery.attempt,
        next_attempt_at=delivery.next_attempt_at,
        last_status_code=delivery.last_status_code,
        last_error=delivery.last_error,
        delivered_at=delivery.delivered_at,
        created_at=delivery.created_at,
        updated_at=delivery.updated_at,
    )


@router.get("/events/{event_id}/deliveries")
async def list_event_deliveries(
    event_id: uuid.UUID,
    session: SessionDep,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> Page[DeliveryRead]:
    items, total = await service.list_event_deliveries(
        session, event_id, limit=limit, offset=offset
    )
    return Page(items=[to_read(d) for d in items], total=total, limit=limit, offset=offset)


@router.get("/deliveries/{delivery_id}")
async def get_delivery(delivery_id: uuid.UUID, session: SessionDep) -> DeliveryRead:
    return to_read(await service.get_delivery(session, delivery_id))

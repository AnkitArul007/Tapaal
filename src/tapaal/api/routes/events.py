"""Management API for Events (requires ``X-API-Key``)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Body, status

from tapaal.api.deps import LimitQuery, OffsetQuery, SessionDep
from tapaal.models.event import Event
from tapaal.schemas.common import Page
from tapaal.schemas.event import EventRead, EventSummary, ReplayAccepted, ReplayRequest
from tapaal.services import deliveries as delivery_service
from tapaal.services import events as service

router = APIRouter(prefix="/events", tags=["events"])


def to_summary(event: Event) -> EventSummary:
    return EventSummary(
        id=event.id,
        source_id=event.source_id,
        method=event.method,
        content_type=event.content_type,
        size_bytes=event.size_bytes,
        signature_status=event.signature_status,
        received_at=event.received_at,
    )


def to_read(event: Event) -> EventRead:
    return EventRead(
        **to_summary(event).model_dump(),
        headers=event.headers,
        query_params=event.query_params,
        source_ip=event.source_ip,
        body=event.body.decode("utf-8", errors="replace"),
    )


@router.get("")
async def list_events(
    session: SessionDep,
    source_id: uuid.UUID | None = None,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> Page[EventSummary]:
    items, total = await service.list_events(
        session, source_id=source_id, limit=limit, offset=offset
    )
    return Page(items=[to_summary(e) for e in items], total=total, limit=limit, offset=offset)


@router.get("/{event_id}")
async def get_event(event_id: uuid.UUID, session: SessionDep) -> EventRead:
    return to_read(await service.get_event(session, event_id))


@router.post("/{event_id}/replay", status_code=status.HTTP_202_ACCEPTED)
async def replay_event(
    event_id: uuid.UUID,
    session: SessionDep,
    data: Annotated[ReplayRequest | None, Body()] = None,
) -> ReplayAccepted:
    deliveries = await delivery_service.replay_event(
        session,
        event_id,
        destination_ids=data.destination_ids if data else None,
        force=data.force if data else False,
    )
    return ReplayAccepted(event_id=event_id, delivery_ids=[d.id for d in deliveries])

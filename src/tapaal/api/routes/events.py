"""Management API for Events (requires ``X-API-Key``)."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, status

from tapaal.api.deps import LimitQuery, OffsetQuery, SessionDep
from tapaal.models.event import Event, SignatureStatus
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
    signature_status: SignatureStatus | None = None,
    method: str | None = None,
    received_after: datetime | None = None,
    received_before: datetime | None = None,
    header_key: str | None = None,
    header_value: str | None = None,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> Page[EventSummary]:
    if (header_key is None) != (header_value is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="header_key and header_value must be provided together",
        )

    received_after = _as_utc(received_after)
    received_before = _as_utc(received_before)
    if (
        received_after is not None
        and received_before is not None
        and received_after > received_before
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="received_after must be before or equal to received_before",
        )

    items, total = await service.list_events(
        session,
        source_id=source_id,
        signature_status=signature_status,
        method=method.upper() if method is not None else None,
        received_after=received_after,
        received_before=received_before,
        header_key=header_key.lower() if header_key is not None else None,
        header_value=header_value,
        limit=limit,
        offset=offset,
    )
    return Page(items=[to_summary(e) for e in items], total=total, limit=limit, offset=offset)


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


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

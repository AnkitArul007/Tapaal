"""Business logic for receiving and querying Events."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from tapaal.core.errors import NotFoundError, SignatureRejectedError
from tapaal.models.event import Event, SignatureStatus
from tapaal.models.source import Source
from tapaal.services.deliveries import stage_deliveries_for_event
from tapaal.signatures import verify_signature


@dataclass(frozen=True, slots=True)
class IncomingRequest:
    """Framework-agnostic view of an incoming webhook request."""

    method: str
    headers: dict[str, str]  # keys lower-cased
    query_params: dict[str, str]
    body: bytes
    source_ip: str | None


async def ingest_event(session: AsyncSession, source: Source, request: IncomingRequest) -> Event:
    """Verify and store a webhook. Raises SignatureRejectedError if the source is strict."""
    status = verify_signature(
        source.signature_provider, source.signing_secret, request.headers, request.body
    )
    if source.reject_invalid_signatures and status in {
        SignatureStatus.INVALID,
        SignatureStatus.MISSING,
    }:
        raise SignatureRejectedError(f"Signature {status.value}")

    event = Event(
        id=uuid.uuid4(),
        source_id=source.id,
        method=request.method,
        headers=request.headers,
        query_params=request.query_params,
        body=request.body,
        content_type=request.headers.get("content-type"),
        size_bytes=len(request.body),
        signature_status=status,
        source_ip=request.source_ip,
    )
    session.add(event)
    await stage_deliveries_for_event(session, event)
    await session.commit()
    await session.refresh(event)
    return event


async def list_events(
    session: AsyncSession,
    *,
    source_id: uuid.UUID | None,
    signature_status: SignatureStatus | None = None,
    method: str | None = None,
    received_after: datetime | None = None,
    received_before: datetime | None = None,
    header_key: str | None = None,
    header_value: str | None = None,
    limit: int,
    offset: int,
) -> tuple[list[Event], int]:
    filters: list[ColumnElement[bool]] = []
    if source_id is not None:
        filters.append(Event.source_id == source_id)
    if signature_status is not None:
        filters.append(Event.signature_status == signature_status)
    if method is not None:
        filters.append(Event.method == method)
    if received_after is not None:
        filters.append(Event.received_at >= received_after)
    if received_before is not None:
        filters.append(Event.received_at <= received_before)
    if header_key is not None and header_value is not None:
        filters.append(Event.headers[header_key].as_string() == header_value)

    total = await session.scalar(select(func.count()).select_from(Event).where(*filters)) or 0
    result = await session.scalars(
        select(Event).where(*filters).order_by(Event.received_at.desc()).limit(limit).offset(offset)
    )
    return list(result), total


async def get_event(session: AsyncSession, event_id: uuid.UUID) -> Event:
    event = await session.get(Event, event_id)
    if event is None:
        raise NotFoundError("Event", event_id)
    return event

"""Management API for Destinations (requires ``X-API-Key``)."""

import uuid

from fastapi import APIRouter, status

from tapaal.api.deps import LimitQuery, OffsetQuery, SessionDep, SettingsDep
from tapaal.models.destination import Destination
from tapaal.schemas.common import Page
from tapaal.schemas.destination import DestinationCreate, DestinationRead, DestinationUpdate
from tapaal.services import destinations as service

router = APIRouter(tags=["destinations"])


def to_read(destination: Destination) -> DestinationRead:
    return DestinationRead(
        id=destination.id,
        source_id=destination.source_id,
        url=destination.url,
        description=destination.description,
        custom_headers=destination.custom_headers,
        timeout_seconds=destination.timeout_seconds,
        max_attempts=destination.max_attempts,
        is_active=destination.is_active,
        created_at=destination.created_at,
        updated_at=destination.updated_at,
    )


@router.post("/sources/{source_id}/destinations", status_code=status.HTTP_201_CREATED)
async def create_destination(
    source_id: uuid.UUID,
    data: DestinationCreate,
    session: SessionDep,
    settings: SettingsDep,
) -> DestinationRead:
    destination = await service.create_destination(
        session, source_id, data, allow_private=settings.allow_private_destinations
    )
    return to_read(destination)


@router.get("/sources/{source_id}/destinations")
async def list_destinations(
    source_id: uuid.UUID,
    session: SessionDep,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> Page[DestinationRead]:
    items, total = await service.list_destinations(session, source_id, limit=limit, offset=offset)
    return Page(items=[to_read(d) for d in items], total=total, limit=limit, offset=offset)


@router.get("/destinations/{destination_id}")
async def get_destination(destination_id: uuid.UUID, session: SessionDep) -> DestinationRead:
    return to_read(await service.get_destination(session, destination_id))


@router.patch("/destinations/{destination_id}")
async def update_destination(
    destination_id: uuid.UUID,
    data: DestinationUpdate,
    session: SessionDep,
    settings: SettingsDep,
) -> DestinationRead:
    destination = await service.update_destination(
        session, destination_id, data, allow_private=settings.allow_private_destinations
    )
    return to_read(destination)


@router.delete("/destinations/{destination_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_destination(destination_id: uuid.UUID, session: SessionDep) -> None:
    await service.delete_destination(session, destination_id)

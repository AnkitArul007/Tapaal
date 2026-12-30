"""Business logic for Destinations."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tapaal.core.errors import NotFoundError
from tapaal.core.ssrf import validate_destination_url
from tapaal.models.destination import Destination
from tapaal.schemas.destination import DestinationCreate, DestinationUpdate
from tapaal.services import sources as source_service


async def create_destination(
    session: AsyncSession,
    source_id: uuid.UUID,
    data: DestinationCreate,
    *,
    allow_private: bool = False,
) -> Destination:
    await source_service.get_source(session, source_id)
    validate_destination_url(data.url, allow_private=allow_private)

    destination = Destination(source_id=source_id, **data.model_dump())
    session.add(destination)
    await session.commit()
    await session.refresh(destination)
    return destination


async def list_destinations(
    session: AsyncSession,
    source_id: uuid.UUID,
    *,
    limit: int,
    offset: int,
) -> tuple[list[Destination], int]:
    await source_service.get_source(session, source_id)
    filters = [Destination.source_id == source_id]
    total = await session.scalar(select(func.count()).select_from(Destination).where(*filters)) or 0
    result = await session.scalars(
        select(Destination)
        .where(*filters)
        .order_by(Destination.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result), total


async def get_destination(session: AsyncSession, destination_id: uuid.UUID) -> Destination:
    destination = await session.get(Destination, destination_id)
    if destination is None:
        raise NotFoundError("Destination", destination_id)
    return destination


async def update_destination(
    session: AsyncSession,
    destination_id: uuid.UUID,
    data: DestinationUpdate,
    *,
    allow_private: bool = False,
) -> Destination:
    destination = await get_destination(session, destination_id)
    updates = data.model_dump(exclude_unset=True)
    if "url" in updates and updates["url"] is not None:
        validate_destination_url(updates["url"], allow_private=allow_private)

    for field, value in updates.items():
        setattr(destination, field, value)
    await session.commit()
    await session.refresh(destination)
    return destination


async def delete_destination(session: AsyncSession, destination_id: uuid.UUID) -> None:
    destination = await get_destination(session, destination_id)
    await session.delete(destination)
    await session.commit()

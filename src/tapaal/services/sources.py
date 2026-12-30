"""Business logic for Sources."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from tapaal.core.errors import ConflictError, NotFoundError
from tapaal.models.source import Source
from tapaal.schemas.source import SourceCreate, SourceUpdate


async def create_source(session: AsyncSession, data: SourceCreate) -> Source:
    source = Source(**data.model_dump())
    session.add(source)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError(f"A source with slug '{data.slug}' already exists") from exc
    await session.refresh(source)
    return source


async def list_sources(
    session: AsyncSession, *, limit: int, offset: int
) -> tuple[list[Source], int]:
    total = await session.scalar(select(func.count()).select_from(Source)) or 0
    result = await session.scalars(
        select(Source).order_by(Source.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result), total


async def get_source(session: AsyncSession, source_id: uuid.UUID) -> Source:
    source = await session.get(Source, source_id)
    if source is None:
        raise NotFoundError("Source", source_id)
    return source


async def get_active_source_by_slug(session: AsyncSession, slug: str) -> Source:
    source = await session.scalar(
        select(Source).where(Source.slug == slug, Source.is_active.is_(True))
    )
    if source is None:
        raise NotFoundError("Source", slug)
    return source


async def update_source(session: AsyncSession, source_id: uuid.UUID, data: SourceUpdate) -> Source:
    source = await get_source(session, source_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    await session.commit()
    await session.refresh(source)
    return source


async def delete_source(session: AsyncSession, source_id: uuid.UUID) -> None:
    source = await get_source(session, source_id)
    await session.delete(source)
    await session.commit()

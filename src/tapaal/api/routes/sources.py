"""Management API for Sources (requires ``X-API-Key``)."""

import uuid

from fastapi import APIRouter, status

from tapaal.api.deps import LimitQuery, OffsetQuery, SessionDep
from tapaal.models.source import Source
from tapaal.schemas.common import Page
from tapaal.schemas.source import SourceCreate, SourceRead, SourceUpdate
from tapaal.services import sources as service

router = APIRouter(prefix="/sources", tags=["sources"])


def to_read(source: Source) -> SourceRead:
    return SourceRead(
        id=source.id,
        name=source.name,
        slug=source.slug,
        description=source.description,
        signature_provider=source.signature_provider,
        has_signing_secret=bool(source.signing_secret),
        reject_invalid_signatures=source.reject_invalid_signatures,
        retention_days=source.retention_days,
        ingest_rps=source.ingest_rps,
        ingest_burst=source.ingest_burst,
        is_active=source.is_active,
        ingest_path=f"/in/{source.slug}",
        created_at=source.created_at,
        updated_at=source.updated_at,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_source(data: SourceCreate, session: SessionDep) -> SourceRead:
    return to_read(await service.create_source(session, data))


@router.get("")
async def list_sources(
    session: SessionDep, limit: LimitQuery = 50, offset: OffsetQuery = 0
) -> Page[SourceRead]:
    items, total = await service.list_sources(session, limit=limit, offset=offset)
    return Page(items=[to_read(s) for s in items], total=total, limit=limit, offset=offset)


@router.get("/{source_id}")
async def get_source(source_id: uuid.UUID, session: SessionDep) -> SourceRead:
    return to_read(await service.get_source(session, source_id))


@router.patch("/{source_id}")
async def update_source(
    source_id: uuid.UUID, data: SourceUpdate, session: SessionDep
) -> SourceRead:
    return to_read(await service.update_source(session, source_id, data))


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(source_id: uuid.UUID, session: SessionDep) -> None:
    await service.delete_source(session, source_id)

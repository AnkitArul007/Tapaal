"""Shared FastAPI dependencies and type aliases."""

from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from tapaal.core.config import Settings, get_settings
from tapaal.core.ratelimit import TokenBucketLimiter, get_ingest_limiter
from tapaal.db.session import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
IngestLimiterDep = Annotated[TokenBucketLimiter, Depends(get_ingest_limiter)]
LimitQuery = Annotated[int, Query(ge=1, le=200)]
OffsetQuery = Annotated[int, Query(ge=0)]

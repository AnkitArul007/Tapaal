"""Liveness and readiness probes (unauthenticated)."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from tapaal import __version__
from tapaal.api.deps import SessionDep

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get("/health/ready", response_model=None)
async def ready(session: SessionDep) -> dict[str, str] | JSONResponse:
    try:
        await session.execute(text("SELECT 1"))
    except Exception:  # pragma: no cover - exercised only when the DB is down
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}

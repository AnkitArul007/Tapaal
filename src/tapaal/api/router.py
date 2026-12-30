"""Top-level router composition."""

from fastapi import APIRouter, Depends

from tapaal.api.routes import deliveries, destinations, events, health, ingest, sources
from tapaal.core.security import require_admin_key

api_v1 = APIRouter(prefix="/api/v1", dependencies=[Depends(require_admin_key)])
api_v1.include_router(sources.router)
api_v1.include_router(destinations.router)
api_v1.include_router(events.router)
api_v1.include_router(deliveries.router)

root_router = APIRouter()
root_router.include_router(health.router)
root_router.include_router(ingest.router)
root_router.include_router(api_v1)

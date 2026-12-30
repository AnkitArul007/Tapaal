"""Public ingest endpoint: third parties send webhooks to ``/in/{slug}``.

This endpoint is intentionally unauthenticated (providers can't send our API key);
authenticity is established by per-source signature verification instead.
"""

from fastapi import APIRouter, Request, status

from tapaal.api.deps import IngestLimiterDep, SessionDep, SettingsDep
from tapaal.core.errors import PayloadTooLargeError
from tapaal.schemas.event import IngestAccepted
from tapaal.services import events as event_service
from tapaal.services import sources as source_service

router = APIRouter(tags=["ingest"])


async def read_limited_body(request: Request, limit: int) -> bytes:
    """Read the body, aborting early once it exceeds ``limit`` bytes."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise PayloadTooLargeError(limit)
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise PayloadTooLargeError(limit)
        chunks.append(chunk)
    return b"".join(chunks)


@router.api_route(
    "/in/{slug}",
    methods=["POST", "PUT", "PATCH"],
    status_code=status.HTTP_202_ACCEPTED,
)
async def ingest(
    slug: str,
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    limiter: IngestLimiterDep,
) -> IngestAccepted:
    source = await source_service.get_active_source_by_slug(session, slug)
    effective_rps = source.ingest_rps if source.ingest_rps is not None else settings.ingest_rps
    effective_burst = (
        source.ingest_burst if source.ingest_burst is not None else settings.ingest_burst
    )
    limiter.consume(source.slug, rps=effective_rps, burst=effective_burst)
    body = await read_limited_body(request, settings.max_body_bytes)
    incoming = event_service.IncomingRequest(
        method=request.method,
        headers={k.lower(): v for k, v in request.headers.items()},
        query_params=dict(request.query_params),
        body=body,
        source_ip=request.client.host if request.client else None,
    )
    event = await event_service.ingest_event(session, source, incoming)
    return IngestAccepted(id=event.id, signature_status=event.signature_status)

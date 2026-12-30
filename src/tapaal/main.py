"""Application factory. Run with: ``uvicorn tapaal.main:app --reload``."""

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp

from tapaal import __version__
from tapaal.api.middleware import RequestIDMiddleware
from tapaal.api.router import root_router
from tapaal.core.config import Environment, get_settings
from tapaal.core.errors import (
    ConflictError,
    InvalidDestinationUrlError,
    NotFoundError,
    PayloadTooLargeError,
    RateLimitExceededError,
    SignatureRejectedError,
    TapaalError,
)
from tapaal.core.logging import configure_logging
from tapaal.db.session import get_sessionmaker
from tapaal.services.worker import DeliveryWorker

ERROR_STATUS: dict[type[Exception], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    PayloadTooLargeError: status.HTTP_413_CONTENT_TOO_LARGE,
    SignatureRejectedError: status.HTTP_401_UNAUTHORIZED,
    InvalidDestinationUrlError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RateLimitExceededError: status.HTTP_429_TOO_MANY_REQUESTS,
}


async def handle_domain_error(_: Request, exc: Exception) -> JSONResponse:
    code = ERROR_STATUS.get(type(exc), status.HTTP_400_BAD_REQUEST)
    headers = (
        {"Retry-After": str(exc.retry_after_seconds)}
        if isinstance(exc, RateLimitExceededError)
        else None
    )
    return JSONResponse(status_code=code, content={"detail": str(exc)}, headers=headers)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    if not settings.worker_enabled or settings.env == Environment.TEST:
        yield
        return

    stop_event = asyncio.Event()
    worker = DeliveryWorker(
        get_sessionmaker(),
        allow_private_destinations=settings.allow_private_destinations,
        batch_size=settings.worker_batch_size,
        poll_seconds=settings.worker_poll_seconds,
    )
    task = asyncio.create_task(worker.run_forever(stop_event))
    try:
        yield
    finally:
        stop_event.set()
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


class TapaalApp(FastAPI):
    def build_middleware_stack(self) -> ASGIApp:
        # Wrap Starlette's ServerErrorMiddleware so even its 500 responses carry the ID.
        return RequestIDMiddleware(super().build_middleware_stack())


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)

    app = TapaalApp(
        title="Tapaal",
        summary="Self-hosted webhook inbox and relay.",
        version=__version__,
        license_info={"name": "Apache-2.0", "identifier": "Apache-2.0"},
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        lifespan=lifespan,
    )
    app.add_exception_handler(TapaalError, handle_domain_error)
    app.include_router(root_router)
    return app


app = create_app()

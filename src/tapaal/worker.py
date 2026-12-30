"""Standalone delivery worker entrypoint: ``python -m tapaal.worker``."""

import asyncio
import contextlib
import logging
import signal

from tapaal.core.config import get_settings
from tapaal.core.logging import configure_logging
from tapaal.db.session import get_sessionmaker
from tapaal.services.worker import DeliveryWorker

logger = logging.getLogger(__name__)


async def _main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)

    worker = DeliveryWorker(
        get_sessionmaker(),
        allow_private_destinations=settings.allow_private_destinations,
        batch_size=settings.worker_batch_size,
        poll_seconds=settings.worker_poll_seconds,
    )
    logger.info("Starting Tapaal delivery worker (batch_size=%d)", settings.worker_batch_size)
    await worker.run_forever(stop_event)


if __name__ == "__main__":  # pragma: no cover
    asyncio.run(_main())

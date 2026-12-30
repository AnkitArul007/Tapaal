"""Postgres-backed async delivery worker using ``SELECT ... FOR UPDATE SKIP LOCKED``."""

import asyncio
import contextlib
import logging
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from tapaal.core.errors import InvalidDestinationUrlError
from tapaal.core.ssrf import (
    HostResolver,
    resolve_and_validate_destination_url,
    system_host_resolver,
)
from tapaal.db.base import utcnow
from tapaal.models.delivery import Delivery, DeliveryStatus

logger = logging.getLogger(__name__)
_SYS_RNG = secrets.SystemRandom()

STRIPPED_HEADERS = frozenset(
    {
        "connection",
        "content-length",
        "expect",
        "host",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
        "x-forwarded-for",
        "x-forwarded-host",
        "x-forwarded-proto",
        "x-real-ip",
    }
)


def compute_backoff_seconds(
    attempt: int,
    *,
    base_seconds: float = 2.0,
    max_seconds: float = 3600.0,
    jitter_fn: Callable[[float, float], float] = _SYS_RNG.uniform,
) -> float:
    """Compute equal-jitter exponential backoff delay after failed ``attempt`` (1-indexed)."""
    cap = min(max_seconds, base_seconds * (2 ** max(0, attempt - 1)))
    return jitter_fn(cap * 0.5, cap)


def build_outbound_headers(
    *,
    event_headers: dict[str, Any],
    custom_headers: dict[str, str],
    delivery_id: uuid.UUID,
    event_id: uuid.UUID,
    source_id: uuid.UUID,
    attempt: int,
) -> dict[str, str]:
    """Filter incoming webhook headers, apply destination custom headers, and attach metadata."""
    by_lower: dict[str, tuple[str, str]] = {}

    for key, raw_val in event_headers.items():
        lower = key.lower()
        if lower in STRIPPED_HEADERS or not isinstance(raw_val, str):
            continue
        if "\r" in key or "\n" in key or "\r" in raw_val or "\n" in raw_val:
            continue
        by_lower[lower] = (key, raw_val)

    for key, val in custom_headers.items():
        if "\r" in key or "\n" in key or "\r" in val or "\n" in val:
            continue
        by_lower[key.lower()] = (key, val)

    metadata = {
        "X-Tapaal-Delivery-Id": str(delivery_id),
        "X-Tapaal-Event-Id": str(event_id),
        "X-Tapaal-Source-Id": str(source_id),
        "X-Tapaal-Attempt": str(attempt),
    }
    for key, val in metadata.items():
        by_lower[key.lower()] = (key, val)

    return dict(by_lower.values())


def build_claim_deliveries_stmt(now: datetime, batch_size: int) -> Select[Delivery]:
    """Build the ``SELECT ... FOR UPDATE SKIP LOCKED`` query for claiming due deliveries."""
    return (
        select(Delivery)
        .where(
            Delivery.status.in_((DeliveryStatus.PENDING, DeliveryStatus.IN_FLIGHT)),
            Delivery.next_attempt_at <= now,
        )
        .order_by(Delivery.next_attempt_at.asc())
        .limit(batch_size)
        .options(selectinload(Delivery.event), selectinload(Delivery.destination))
        .with_for_update(skip_locked=True)
    )


@dataclass(frozen=True, slots=True)
class ClaimedJob:
    delivery_id: uuid.UUID
    event_id: uuid.UUID
    source_id: uuid.UUID
    destination_url: str
    destination_is_active: bool
    custom_headers: dict[str, str]
    timeout_seconds: int
    max_attempts: int
    attempt: int
    event_headers: dict[str, Any]
    event_body: bytes


@dataclass(frozen=True, slots=True)
class DeliveryOutcome:
    delivery_id: uuid.UUID
    succeeded: bool
    permanent_failure: bool
    status_code: int | None
    error: str | None


class DeliveryWorker:
    """Claims batches of due deliveries from PostgreSQL and forwards them via HTTP POST."""

    def __init__(
        self,
        sessionmaker: async_sessionmaker[AsyncSession],
        *,
        http_client: httpx.AsyncClient | None = None,
        allow_private_destinations: bool = False,
        batch_size: int = 25,
        poll_seconds: float = 1.0,
        lease_buffer_seconds: int = 30,
        resolver: HostResolver = system_host_resolver,
        clock: Callable[[], datetime] = utcnow,
        jitter_fn: Callable[[float, float], float] = _SYS_RNG.uniform,
    ) -> None:
        self.sessionmaker = sessionmaker
        self._external_client = http_client
        self.allow_private_destinations = allow_private_destinations
        self.batch_size = batch_size
        self.poll_seconds = poll_seconds
        self.lease_buffer_seconds = lease_buffer_seconds
        self.resolver = resolver
        self.clock = clock
        self.jitter_fn = jitter_fn

    async def _claim_batch(self) -> list[ClaimedJob]:
        now = self.clock()
        async with self.sessionmaker() as session:
            rows = list(await session.scalars(build_claim_deliveries_stmt(now, self.batch_size)))
            if not rows:
                return []

            jobs: list[ClaimedJob] = []
            for delivery in rows:
                dest = delivery.destination
                event = delivery.event
                delivery.status = DeliveryStatus.IN_FLIGHT
                delivery.attempt += 1
                lease_seconds = max(dest.timeout_seconds, 30) + self.lease_buffer_seconds
                delivery.next_attempt_at = now + timedelta(seconds=lease_seconds)

                jobs.append(
                    ClaimedJob(
                        delivery_id=delivery.id,
                        event_id=event.id,
                        source_id=event.source_id,
                        destination_url=dest.url,
                        destination_is_active=dest.is_active,
                        custom_headers=dict(dest.custom_headers),
                        timeout_seconds=dest.timeout_seconds,
                        max_attempts=dest.max_attempts,
                        attempt=delivery.attempt,
                        event_headers=dict(event.headers),
                        event_body=event.body,
                    )
                )
            await session.commit()
            return jobs

    async def _deliver_one(self, client: httpx.AsyncClient, job: ClaimedJob) -> DeliveryOutcome:
        if not job.destination_is_active:
            return DeliveryOutcome(
                delivery_id=job.delivery_id,
                succeeded=False,
                permanent_failure=True,
                status_code=None,
                error="Destination is inactive",
            )

        try:
            await resolve_and_validate_destination_url(
                job.destination_url,
                allow_private=self.allow_private_destinations,
                resolver=self.resolver,
            )
        except InvalidDestinationUrlError as exc:
            return DeliveryOutcome(
                delivery_id=job.delivery_id,
                succeeded=False,
                permanent_failure=True,
                status_code=None,
                error=f"SSRF blocked: {exc}",
            )

        headers = build_outbound_headers(
            event_headers=job.event_headers,
            custom_headers=job.custom_headers,
            delivery_id=job.delivery_id,
            event_id=job.event_id,
            source_id=job.source_id,
            attempt=job.attempt,
        )

        try:
            response = await client.post(
                job.destination_url,
                content=job.event_body,
                headers=headers,
                timeout=float(job.timeout_seconds),
                follow_redirects=False,
            )
        except httpx.HTTPError as exc:
            return DeliveryOutcome(
                delivery_id=job.delivery_id,
                succeeded=False,
                permanent_failure=job.attempt >= job.max_attempts,
                status_code=None,
                error=f"{type(exc).__name__}: {exc}"[:500],
            )

        if 200 <= response.status_code < 300:
            return DeliveryOutcome(
                delivery_id=job.delivery_id,
                succeeded=True,
                permanent_failure=False,
                status_code=response.status_code,
                error=None,
            )

        if 300 <= response.status_code < 400:
            error_msg = f"HTTP {response.status_code} (redirects disabled)"
        else:
            error_msg = f"HTTP {response.status_code}"

        return DeliveryOutcome(
            delivery_id=job.delivery_id,
            succeeded=False,
            permanent_failure=job.attempt >= job.max_attempts,
            status_code=response.status_code,
            error=error_msg,
        )

    async def _record_outcomes(self, outcomes: list[DeliveryOutcome]) -> None:
        finished_at = self.clock()
        by_id = {outcome.delivery_id: outcome for outcome in outcomes}
        async with self.sessionmaker() as session:
            rows = list(
                await session.scalars(select(Delivery).where(Delivery.id.in_(by_id.keys())))
            )
            for delivery in rows:
                outcome = by_id[delivery.id]
                delivery.last_status_code = outcome.status_code
                delivery.last_error = outcome.error
                if outcome.succeeded:
                    delivery.status = DeliveryStatus.SUCCEEDED
                    delivery.delivered_at = finished_at
                elif outcome.permanent_failure:
                    delivery.status = DeliveryStatus.FAILED
                else:
                    delay = compute_backoff_seconds(delivery.attempt, jitter_fn=self.jitter_fn)
                    delivery.status = DeliveryStatus.PENDING
                    delivery.next_attempt_at = finished_at + timedelta(seconds=delay)
            await session.commit()

    async def process_batch(self) -> int:
        """Claim and execute up to ``batch_size`` due deliveries; return count processed."""
        jobs = await self._claim_batch()
        if not jobs:
            return 0

        if self._external_client is not None:
            outcomes = list(
                await asyncio.gather(*(self._deliver_one(self._external_client, j) for j in jobs))
            )
        else:
            async with httpx.AsyncClient(follow_redirects=False) as client:
                outcomes = list(await asyncio.gather(*(self._deliver_one(client, j) for j in jobs)))

        await self._record_outcomes(outcomes)
        return len(jobs)

    async def run_forever(self, stop_event: asyncio.Event | None = None) -> None:
        """Continuously poll and deliver queued events until ``stop_event`` is set."""
        stopper = stop_event or asyncio.Event()
        async with httpx.AsyncClient(follow_redirects=False) as owned_client:
            active_client = self._external_client or owned_client
            saved_client = self._external_client
            self._external_client = active_client
            try:
                while not stopper.is_set():
                    try:
                        processed = await self.process_batch()
                    except Exception:
                        logger.exception("Delivery worker batch failed")
                        processed = 0

                    if processed < self.batch_size:
                        with contextlib.suppress(TimeoutError):
                            await asyncio.wait_for(stopper.wait(), timeout=self.poll_seconds)
            finally:
                self._external_client = saved_client

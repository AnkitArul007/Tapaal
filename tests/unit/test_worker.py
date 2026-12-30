import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.dialects import postgresql

from tapaal.services.worker import (
    build_claim_deliveries_stmt,
    build_outbound_headers,
    compute_backoff_seconds,
)

pytestmark = pytest.mark.unit


def test_compute_backoff_exponential_and_capped() -> None:
    # Deterministic jitter returning the upper bound
    def max_jitter(_low: float, high: float) -> float:
        return high

    assert compute_backoff_seconds(1, base_seconds=2.0, jitter_fn=max_jitter) == 2.0
    assert compute_backoff_seconds(2, base_seconds=2.0, jitter_fn=max_jitter) == 4.0
    assert compute_backoff_seconds(3, base_seconds=2.0, jitter_fn=max_jitter) == 8.0
    assert (
        compute_backoff_seconds(20, base_seconds=2.0, max_seconds=60.0, jitter_fn=max_jitter)
        == 60.0
    )

    # Default jitter always stays within [0.5 * cap, cap]
    for _ in range(25):
        delay = compute_backoff_seconds(3, base_seconds=2.0)
        assert 4.0 <= delay <= 8.0


def test_build_outbound_headers_strips_unsafe_and_merges_custom() -> None:
    delivery_id = uuid.uuid4()
    event_id = uuid.uuid4()
    source_id = uuid.uuid4()

    headers = build_outbound_headers(
        event_headers={
            "host": "tapaal.example.com",
            "content-length": "42",
            "connection": "keep-alive",
            "x-forwarded-for": "1.2.3.4",
            "content-type": "application/json",
            "x-hub-signature-256": "sha256=abcdef",
            "user-agent": "GitHub-Hookshot/1",
            "x-bad": "line1\r\nEvil: 1",
        },
        custom_headers={
            "User-Agent": "Tapaal-Relay/0.2",
            "X-Service-Token": "secret_tok",
        },
        delivery_id=delivery_id,
        event_id=event_id,
        source_id=source_id,
        attempt=2,
    )

    lower_keys = {k.lower() for k in headers}
    assert "host" not in lower_keys
    assert "content-length" not in lower_keys
    assert "connection" not in lower_keys
    assert "x-forwarded-for" not in lower_keys
    assert "x-bad" not in lower_keys

    assert headers["content-type"] == "application/json"
    assert headers["x-hub-signature-256"] == "sha256=abcdef"
    assert headers["User-Agent"] == "Tapaal-Relay/0.2"
    assert headers["X-Service-Token"] == "secret_tok"
    assert headers["X-Tapaal-Delivery-Id"] == str(delivery_id)
    assert headers["X-Tapaal-Event-Id"] == str(event_id)
    assert headers["X-Tapaal-Source-Id"] == str(source_id)
    assert headers["X-Tapaal-Attempt"] == "2"


def test_claim_query_compiles_for_update_skip_locked_on_postgres() -> None:
    stmt = build_claim_deliveries_stmt(datetime(2026, 12, 30, tzinfo=UTC), batch_size=25)
    compiled = str(stmt.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE SKIP LOCKED" in compiled

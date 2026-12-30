# 0003. Use PostgreSQL as the delivery queue

- **Status:** Accepted
- **Date:** 2026-12-30
- **Deciders:** Ankit, Saket, Siddharth

## Context

Forwarding webhooks needs a durable queue with retries. Adding Redis/RabbitMQ/Celery makes
self-hosting harder.

## Decision

Deliveries are rows in a `deliveries` table (`status`, `attempt`, `next_attempt_at`, `last_error`).
Workers claim work with `SELECT ... FOR UPDATE SKIP LOCKED LIMIT n` inside a transaction.
Retry schedule: exponential backoff with jitter, capped, configurable max attempts.

## Consequences

- Only one infrastructure dependency. Transactional: event + deliveries are created atomically.
- Throughput ceiling is lower than a dedicated broker (fine for thousands of events/minute).
- Worker tests require PostgreSQL (SQLite has no `SKIP LOCKED`) — mark them accordingly.

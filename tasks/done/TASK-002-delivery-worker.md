---
id: TASK-002
title: Build Postgres-backed delivery worker with retries
status: done
priority: P1
area: delivery
assignee: AI agent for Ankit
depends_on: [TASK-001]
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-002: Build Postgres-backed delivery worker with retries

## Goal

Automatically forward every eligible ingested event to each active destination of its source, retrying failed deliveries with exponential backoff using PostgreSQL as the queue.

## Context

- Relevant files: `src/tapaal/services/events.py`, `src/tapaal/models/`, `SECURITY.md` §6
- Relevant docs/ADRs/skills: `docs/adr/0003-postgres-as-queue.md`, `docs/adr/0004-store-and-flag-signatures.md`, `skills/database-migration/SKILL.md`

## Acceptance criteria

- [x] `Delivery` model & migration (`id`, `event_id`, `destination_id`, `status` pending/in_flight/succeeded/failed, `attempt`, `next_attempt_at`, `last_status_code`, `last_error`, `delivered_at`, timestamps)
- [x] Ingesting an event atomically enqueues `pending` deliveries for active destinations (skipping events with `invalid`/`missing` signature per ADR 0004)
- [x] Async worker claims batches via `SELECT ... FOR UPDATE SKIP LOCKED`, POSTs raw body + safe headers via `httpx.AsyncClient`
- [x] SSRF protection at DNS resolution / connect time (block private, loopback, link-local ranges unless explicitly enabled; disable redirects to blocked ranges)
- [x] Exponential backoff with jitter up to `destination.max_attempts`, then mark `failed`
- [x] Read endpoints: `GET /api/v1/events/{event_id}/deliveries` and `GET /api/v1/deliveries/{delivery_id}`
- [x] Tests with `httpx.MockTransport` covering success, 500 retry, max-attempts failure, and skipped invalid-signature events
- [x] CHANGELOG `[Unreleased]` + docs updated

## Out of scope

- Manual replay endpoint (`TASK-003`).

## Log

- 2026-12-30 — Ankit: created backlog item for v0.2 Relay milestone.
- 2026-12-30 — AI agent for Ankit: claimed task and started implementation.
- 2026-12-30 — AI agent for Ankit: implemented `Delivery` model, migration `0003`, atomic enqueue on ingest, DNS SSRF & redirect guard, async `SKIP LOCKED` delivery worker with equal-jitter exponential backoff, read endpoints, and unit + integration tests.

## Follow-ups

- Dead-letter alerting webhook when a delivery permanently fails.

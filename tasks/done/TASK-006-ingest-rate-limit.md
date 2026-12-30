---
id: TASK-006
title: Add per-source rate limiting on public ingest
status: done
priority: P2
area: security
assignee: AI agent for Ankit
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-006: Add per-source rate limiting on public ingest

## Goal

Protect `/in/{slug}` against accidental webhook storms or abuse filling the database, without introducing Redis.

## Context

- Relevant files: `src/tapaal/api/routes/ingest.py`, `src/tapaal/core/config.py`, `src/tapaal/core/errors.py`
- Relevant docs/ADRs/skills: `docs/adr/0004-store-and-flag-signatures.md`, `SECURITY.md`

## Acceptance criteria

- [x] Configurable token-bucket or sliding-window limiter per source slug (default e.g. `TAPAAL_INGEST_RPS=50`, burst `100`), overrideable per source
- [x] Returns `429 Too Many Requests` with `Retry-After` header via a `RateLimitExceededError` in `core/errors.py`
- [x] Document multi-worker caveat if in-memory, or use lightweight Postgres bucket if shared
- [x] Unit + integration tests verifying 429 and `Retry-After`
- [x] Update `SECURITY.md` and `README.md`

## Out of scope

- Distributed Redis rate limiting.

## Log

- 2026-12-30 — Ankit: created backlog item.
- 2026-12-30 — AI agent for Ankit: implemented bounded-LRU per-source token-bucket limiter (`core/ratelimit.py`), `429` + `Retry-After`, per-source overrides, migration `0006`, multi-worker docs, and unit + integration tests.

## Follow-ups

- Per-IP rate limiting behind trusted `X-Forwarded-For` proxies.

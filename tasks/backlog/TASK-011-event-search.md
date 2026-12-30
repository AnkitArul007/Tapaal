---
id: TASK-011
title: Add event search and filtering API
status: backlog
priority: P2
area: core-api
assignee:
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-011: Add event search and filtering API

## Goal

Let operators filter `/api/v1/events` by signature status, HTTP method, time range, and header key/value so they can find a specific webhook among thousands.

## Context

- Relevant files: `src/tapaal/api/routes/events.py`, `src/tapaal/services/events.py`, `src/tapaal/models/event.py`
- Relevant docs/ADRs/skills: `skills/add-api-endpoint/SKILL.md`, `skills/database-migration/SKILL.md`

## Acceptance criteria

- [ ] Query filters on `GET /api/v1/events`: `signature_status`, `method`, `received_after`, `received_before`
- [ ] Composite index `(source_id, received_at DESC)` via Alembic migration
- [ ] Integration tests for each filter and combinations + invalid date range `422`
- [ ] README API table + CHANGELOG updated

## Out of scope

- Full-text / arbitrary JSONPath body search (can be added later with Postgres GIN index).

## Log

- 2026-12-30 — Ankit: created backlog item.

## Follow-ups

- Postgres JSONB GIN index for filtering by payload event type.

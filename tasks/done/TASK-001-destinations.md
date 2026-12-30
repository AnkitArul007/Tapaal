---
id: TASK-001
title: Add destinations per source
status: done
priority: P1
area: delivery
assignee: AI agent for Ankit
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-001: Add destinations per source

## Goal

Allow an operator to attach one or more HTTP target URLs ("destinations") to a source so Tapaal knows where to forward incoming webhooks.

## Context

- Relevant files: `src/tapaal/models/`, `src/tapaal/schemas/`, `src/tapaal/services/`, `src/tapaal/api/routes/`
- Relevant docs/ADRs/skills: `docs/architecture.md`, `skills/add-api-endpoint/SKILL.md`, `skills/database-migration/SKILL.md`

## Acceptance criteria

- [x] `Destination` model (`id`, `source_id` FK cascade, `url`, `description`, `custom_headers` JSONType, `timeout_seconds` default 10, `max_attempts` default 5, `is_active` default True, timestamps) imported in `models/__init__.py`
- [x] Alembic migration creating `destinations` table
- [x] CRUD endpoints under `/api/v1/sources/{source_id}/destinations` and `/api/v1/destinations/{destination_id}`
- [x] Validate `url` is `http://` or `https://`; reject private/loopback/link-local hosts unless `TAPAAL_ALLOW_PRIVATE_DESTINATIONS=true` (for local dev)
- [x] Tests added (happy path, invalid URL, SSRF host validation, 404, auth); full check passes
- [x] CHANGELOG `[Unreleased]` + README API table updated

## Out of scope

- Actually sending HTTP requests or queueing deliveries (that is `TASK-002`).

## Log

- 2026-12-30 — Ankit: created backlog item for v0.2 Relay milestone.
- 2026-12-30 — AI agent for Ankit: claimed task and started implementation.
- 2026-12-30 — AI agent for Ankit: added `Destination` model, migration `0002`, SSRF URL/IP validator (`core/ssrf.py`), CRUD routes/services, and unit + integration tests. All checks green.

## Follow-ups

- Per-destination outbound signing secret so receivers can verify Tapaal forwarded the webhook.

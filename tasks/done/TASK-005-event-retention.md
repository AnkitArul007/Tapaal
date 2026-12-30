---
id: TASK-005
title: Add configurable event retention and cleanup job
status: done
priority: P2
area: data
assignee: AI agent for Ankit
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-005: Add configurable event retention and cleanup job

## Goal

Prevent unbounded PostgreSQL disk growth by automatically pruning events older than a global or per-source retention window.

## Context

- Relevant files: `src/tapaal/models/source.py`, `src/tapaal/models/event.py`, `src/tapaal/services/events.py`
- Relevant docs/ADRs/skills: `skills/database-migration/SKILL.md`

## Acceptance criteria

- [x] Optional `retention_days: int | None` on `Source` + global default `TAPAAL_DEFAULT_RETENTION_DAYS` (default `30`, `0` disables pruning)
- [x] Batch delete query (`DELETE ... WHERE id IN (SELECT ... LIMIT 1000)`) to avoid long table locks
- [x] Periodic background task or CLI command `python -m tapaal.cli prune`
- [x] Tests verifying expired events are deleted while recent events remain untouched
- [x] CHANGELOG `[Unreleased]` + README configuration table updated

## Out of scope

- Archiving pruned events to S3 / object storage.

## Log

- 2026-12-30 — Ankit: created backlog item.
- 2026-12-30 — AI agent for Ankit: added `retention_days` on `Source`, `TAPAAL_DEFAULT_RETENTION_DAYS`, batch pruning in `services/retention.py`, `python -m tapaal.cli prune`, migration `0005`, and integration tests.

## Follow-ups

- Cold-storage export to S3-compatible buckets before deletion.

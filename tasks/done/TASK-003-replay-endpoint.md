---
id: TASK-003
title: Add manual replay endpoint for stored events
status: done
priority: P1
area: core-api
assignee: AI agent for Ankit
depends_on: [TASK-002]
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-003: Add manual replay endpoint for stored events

## Goal

Let operators replay a previously stored webhook event to all active destinations (or a specific destination) after fixing a downstream bug or outage.

## Context

- Relevant files: `src/tapaal/api/routes/events.py`, `src/tapaal/services/events.py`
- Relevant docs/ADRs/skills: `skills/add-api-endpoint/SKILL.md`, `skills/write-tests/SKILL.md`

## Acceptance criteria

- [x] `POST /api/v1/events/{event_id}/replay` (optional body `{"destination_ids": [...]}`) returns `202` with newly created delivery IDs
- [x] Works even if the original event had `invalid` signature only when `force: true` is explicitly passed in the request body
- [x] Integration tests for replay all, replay single destination, unknown event 404, and `force` flag behavior
- [x] CHANGELOG `[Unreleased]` + README API table updated

## Out of scope

- Bulk replay by filter/time window (future task once `TASK-011` lands).

## Log

- 2026-12-30 — Ankit: created backlog item.
- 2026-12-30 — AI agent for Ankit: implemented `POST /api/v1/events/{event_id}/replay`, `ReplayRequest`/`ReplayAccepted` schemas, `force` signature override, and integration tests.

## Follow-ups

- Bulk replay endpoint (`POST /api/v1/events/replay-batch`).

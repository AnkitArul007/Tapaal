---
id: TASK-008
title: Create `tapaal listen` CLI for forwarding events to localhost
status: backlog
priority: P2
area: core-api
assignee:
depends_on: [TASK-002]
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-008: Create `tapaal listen` CLI for forwarding events to localhost

## Goal

Let developers stream webhooks from a self-hosted Tapaal server straight to `http://localhost:<port>` during local development (`pip install tapaal` → `tapaal listen --source my-repo --forward http://localhost:3000/webhooks`).

## Context

- Relevant files: `pyproject.toml` (`[project.scripts]`), `src/tapaal/api/routes/events.py`
- Relevant docs/ADRs/skills: `docs/roadmap.md`, `skills/add-api-endpoint/SKILL.md`

## Acceptance criteria

- [ ] Server-Sent Events (SSE) or WebSocket stream endpoint `/api/v1/sources/{source_id}/stream` (API-key authenticated)
- [ ] Console entry point `tapaal = "tapaal.cli:main"` in `pyproject.toml`
- [ ] CLI connects to stream, forwards each event to `--forward` URL using `httpx`, prints status code & latency
- [ ] Reconnects automatically with backoff if connection drops
- [ ] Tests for stream endpoint and CLI forwarding loop
- [ ] README section documenting `pip install tapaal` + `tapaal listen`

## Out of scope

- TUI / curses dashboard (keep output clean plain text first).

## Log

- 2026-12-30 — Ankit: created backlog item (drives PyPI downloads & adoption!).

## Follow-ups

- `tapaal replay <event-id>` and `tapaal tail` subcommands.

---
id: TASK-009
title: Add structured JSON logging and X-Request-ID correlation
status: backlog
priority: P2
area: devops
assignee:
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-009: Add structured JSON logging and X-Request-ID correlation

## Goal

Emit machine-parsable JSON logs in production and attach a correlation `X-Request-ID` to every request and log record for easy debugging.

## Context

- Relevant files: `src/tapaal/core/logging.py`, `src/tapaal/core/config.py`, `src/tapaal/main.py`
- Relevant docs/ADRs/skills: `docs/coding-standards.md`, `SECURITY.md`

## Acceptance criteria

- [ ] `TAPAAL_LOG_FORMAT=text|json` setting (defaults to `json` when `TAPAAL_ENV=production`, `text` otherwise) using stdlib `logging.Formatter` + `json.dumps` (no new dependency needed)
- [ ] ASGI middleware reading incoming `X-Request-ID` (validated safe ASCII, max 64 chars) or generating a UUIDv4, storing in `contextvars`, and echoing in response `X-Request-ID`
- [ ] Ensure `X-API-Key`, `Authorization`, and `signing_secret` are never logged
- [ ] Unit + integration tests checking `X-Request-ID` propagation and JSON log output
- [ ] CHANGELOG + `.env.example` updated

## Out of scope

- OpenTelemetry tracing export.

## Log

- 2026-12-30 — Ankit: created backlog item.

## Follow-ups

- Optional OpenTelemetry instrumentation extra (`tapaal[otel]`).

---
id: TASK-009
title: Add structured JSON logging and X-Request-ID correlation
status: done
priority: P2
area: devops
assignee: Codex for Siddharth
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

- [x] `TAPAAL_LOG_FORMAT=text|json` setting (defaults to `json` when `TAPAAL_ENV=production`, `text` otherwise) using stdlib `logging.Formatter` + `json.dumps` (no new dependency needed)
- [x] ASGI middleware reading incoming `X-Request-ID` (validated safe ASCII, max 64 chars) or generating a UUIDv4, storing in `contextvars`, and echoing in response `X-Request-ID`
- [x] Ensure `X-API-Key`, `Authorization`, and `signing_secret` are never logged
- [x] Unit + integration tests checking `X-Request-ID` propagation and JSON log output
- [x] CHANGELOG + `.env.example` updated

## Out of scope

- OpenTelemetry tracing export.

## Log

- 2026-12-30 — Codex: Added request correlation, safe access logs and format selection for the API, CLI and worker. Ruff, mypy and 178 tests passed with 89% coverage.

- 2026-12-30 — Ankit: created backlog item.

## Follow-ups

- Optional OpenTelemetry instrumentation extra (`tapaal[otel]`).

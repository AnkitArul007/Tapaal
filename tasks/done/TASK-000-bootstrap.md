---
id: TASK-000
title: Bootstrap project structure and v0.1 inbox
status: done
priority: P0
area: core-api
assignee: Ankit (with AI agent)
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-000: Bootstrap project structure and v0.1 inbox

## Goal

Create a well-structured open-source repository that humans and AI agents can contribute to, with
a working v0.1: sources, ingest, signature verification, events API.

## Acceptance criteria

- [x] README, LICENSE (Apache-2.0), CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, GOVERNANCE, MAINTAINERS, CHANGELOG, IMPRINT
- [x] AGENTS.md (+ CLAUDE.md, GEMINI.md, copilot-instructions pointers)
- [x] docs/: architecture, coding standards, development, roadmap, ADRs 0001–0004
- [x] skills/ playbooks; tasks/ board with backlog
- [x] FastAPI app: sources CRUD, `/in/{slug}`, GitHub/Stripe/HMAC verifiers, events API, health
- [x] Alembic initial migration; Docker + docker-compose
- [x] Unit + integration tests, coverage ≥ 80%
- [x] CI (ruff, mypy, pytest on SQLite + Postgres, migration check, pip-audit, CodeQL), Dependabot, templates

## Log

- 2026-12-30 — Ankit: project named Tapaal; stack fixed per ADR 0002. 48 tests passing.

## Follow-ups

- Replace placeholder GitHub handles / emails (TASK-012).

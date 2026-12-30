# 0002. Python, FastAPI, PostgreSQL, SQLAlchemy

- **Status:** Accepted
- **Date:** 2026-12-30
- **Deciders:** Ankit, Rahul, Saket, Anshu, Siddharth

## Context

We need a backend that handles many concurrent small HTTP requests (I/O bound), is easy for all
five maintainers to contribute to, and has a strong typing story so AI agents and humans make fewer mistakes.

## Decision

- **Python 3.12+** with **FastAPI** (async, Pydantic validation, auto OpenAPI docs).
- **PostgreSQL** as the only stateful dependency.
- **SQLAlchemy 2.0 (async) + asyncpg**, migrations with **Alembic**.
- **uv** for dependency management, **ruff** for lint/format, **mypy --strict**, **pytest**.
- Backend-only for now; any UI is a separate future project.

## Consequences

- One language and one datastore keep self-hosting simple (`docker compose up`).
- Tests run on SQLite by default for speed, so models must stay portable (use `JSONType`, generic `Uuid`).
  CI also runs the suite on real PostgreSQL to catch divergences.

## Alternatives considered

- Django — heavier, sync-first ORM.
- Go — great fit for performance, but the team's strongest language is Python.
- MongoDB — we want transactions and `SKIP LOCKED` queues (see ADR 0003).

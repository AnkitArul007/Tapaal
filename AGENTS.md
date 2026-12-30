# AGENTS.md — Guide for AI coding agents

This file is the **single source of truth** for any AI agent (Claude Code, Codex, Gemini,
Antigravity, Copilot, Cursor, ...) working in this repository. `CLAUDE.md` and other agent files
just point here. Humans are welcome to read it too — it's the fastest onboarding doc we have.

## 1. What this project is

**Tapaal** is a self-hosted webhook inbox and relay: it gives each integration a URL
(`/in/{slug}`), verifies signatures, stores every request in PostgreSQL, and (soon) forwards and
replays them. Backend only. Python 3.12 · FastAPI · SQLAlchemy 2.0 async · PostgreSQL · Alembic · uv.

## 2. Read before you code (in this order)

1. [docs/architecture.md](docs/architecture.md) — layers, data model, request flow. **Respect the layering.**
2. [docs/coding-standards.md](docs/coding-standards.md) — style and conventions.
3. [SECURITY.md](SECURITY.md) § "Security design" — non-negotiable security rules.
4. [tasks/README.md](tasks/README.md) — how work is tracked; your task file lives in `tasks/`.
5. The relevant playbook in [skills/](skills/README.md) for what you're about to do.
6. [docs/adr/](docs/adr/README.md) — before proposing any architectural change.

## 3. Repository map

```
src/tapaal/
  main.py              app factory + domain-error → HTTP mapping
  core/                config (env TAPAAL_*), security (API key), errors, logging
  db/                  Base, JSONType, utcnow, async engine/session
  models/              SQLAlchemy models (import new ones in models/__init__.py!)
  schemas/             Pydantic request/response models = public API contract
  services/            business logic — NO FastAPI imports, raise core.errors
  signatures/          per-provider webhook signature verifiers (pure functions)
  api/deps.py          SessionDep, SettingsDep, LimitQuery, OffsetQuery
  api/router.py        router composition; /api/v1 requires X-API-Key
  api/routes/          thin HTTP handlers
migrations/versions/   Alembic migrations
tests/unit/            no I/O
tests/integration/     through HTTP, real DB (SQLite default, Postgres in CI)
skills/                step-by-step playbooks (SKILL.md each)
tasks/                 backlog/ → in-progress/ → done/
docs/                  architecture, standards, development, roadmap, adr/
```

## 4. Commands (always run through `uv run`)

```bash
uv sync                              # install
uv run pytest                        # tests (SQLite, no setup)
uv run ruff format . && uv run ruff check . --fix
uv run mypy                          # strict
uv run alembic revision --autogenerate -m "msg"   # needs Postgres running
uv run uvicorn tapaal.main:app --reload
```

**Definition of done — all must pass before you say you're finished:**

```bash
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov
```

## 5. Golden rules

1. **Work from a task.** Find or create a task file in `tasks/` (use `tasks/TEMPLATE.md`). Move it
   to `in-progress/` when starting and to `done/` when finished, updating its checklist and log.
2. **Stay in scope.** Do only what the task asks. Note unrelated problems in the task's "Follow-ups"
   or as a new backlog task — don't fix them silently.
3. **Layering:** routes → services → models. Services never import FastAPI or raise `HTTPException`.
4. **Tests are mandatory** for every behavior change. Bug fix ⇒ a test that fails without the fix.
5. **Model change ⇒ Alembic migration** in the same change. Never edit merged migrations.
6. **Security** (see SECURITY.md): constant-time compares, secrets are write-only & never logged,
   no raw SQL strings, validate input, SSRF-guard outgoing requests.
7. **No new runtime dependency** without stating why in the PR; licenses must be Apache-2.0 compatible.
8. **Docs move with code:** update README/API tables, `CHANGELOG.md` (`[Unreleased]`), architecture
   docs, and add an ADR for significant decisions.
9. **Never** commit secrets, `.env`, or generated junk; never disable lint rules/tests to get green;
   never push to `main` directly or force-push shared branches.
10. **When unsure, ask** the human (or leave a clear question in the task file) instead of guessing.

## 6. Conventions cheat-sheet

- Types: `X | None`, `list[str]`, `Mapped[...]`, `Annotated[...]` deps. mypy strict must pass.
- IDs are `uuid.UUID`; timestamps are tz-aware UTC via `db.base.utcnow`.
- List endpoints return `Page[T]` with `limit`/`offset`.
- Status codes: 201 create · 202 ingest · 204 delete · 401 auth · 404 · 409 · 413 · 422.
- New domain error ⇒ class in `core/errors.py` + entry in `main.py:ERROR_STATUS`.
- Commits: Conventional Commits (`feat(scope): ...`). Branches: `feat/…`, `fix/…`.

## 7. Playbooks (skills)

| I want to… | Read |
|---|---|
| Pick up and complete a task | [skills/work-on-a-task](skills/work-on-a-task/SKILL.md) |
| Add an API endpoint | [skills/add-api-endpoint](skills/add-api-endpoint/SKILL.md) |
| Change the database schema | [skills/database-migration](skills/database-migration/SKILL.md) |
| Write tests | [skills/write-tests](skills/write-tests/SKILL.md) |
| Support a new webhook provider | [skills/add-signature-provider](skills/add-signature-provider/SKILL.md) |
| Review a pull request | [skills/review-pr](skills/review-pr/SKILL.md) |
| Cut a release | [skills/release](skills/release/SKILL.md) |

## 8. People

See [MAINTAINERS.md](MAINTAINERS.md). Area owners: Rahul (core API), Saket (delivery),
Anshu (security), Siddharth (data & DevOps), Ankit (lead/architecture). Tag the owner in your PR.

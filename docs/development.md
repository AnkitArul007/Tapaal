# Development Guide

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (installs Python 3.12 for you)
- [Docker](https://docs.docker.com/get-docker/) (for PostgreSQL) — or a local PostgreSQL 15+
- Git

## First-time setup

```bash
git clone https://github.com/tapaal-dev/tapaal.git
cd tapaal
uv sync                        # creates .venv with all deps (incl. dev)
uv run pre-commit install      # git hooks: ruff, gitleaks, etc.
cp .env.example .env           # Windows PowerShell: Copy-Item .env.example .env
```

## Run the app

```bash
docker compose up -d db                     # just Postgres
uv run alembic upgrade head                 # apply migrations
uv run uvicorn tapaal.main:app --reload     # http://localhost:8000/docs
```

Or run everything in Docker: `docker compose up --build`.

## Everyday commands

| Task | Command |
|---|---|
| Run tests (SQLite, no setup) | `uv run pytest` |
| Tests with coverage | `uv run pytest --cov` |
| Tests against Postgres | set `TAPAAL_TEST_DATABASE_URL`, then `uv run pytest` |
| Format | `uv run ruff format .` |
| Lint (+autofix) | `uv run ruff check . --fix` |
| Type-check | `uv run mypy` |
| All pre-commit hooks | `uv run pre-commit run --all-files` |
| New migration | `uv run alembic revision --autogenerate -m "add destinations"` |
| Apply / rollback migration | `uv run alembic upgrade head` / `uv run alembic downgrade -1` |
| Dependency audit | `uv run pip-audit` |
| Add a dependency | `uv add <pkg>` / `uv add --dev <pkg>` |

## The full pre-push check

```bash
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov
```

## Troubleshooting

- **`admin_api_key` field required** — you have no `.env`; copy `.env.example`.
- **`connection refused` on 5432** — start Postgres: `docker compose up -d db`.
- **Alembic autogenerate sees no changes** — import your new model in `src/tapaal/models/__init__.py`.

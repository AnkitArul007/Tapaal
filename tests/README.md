# Tests

| Folder | What goes here | Speed |
|---|---|---|
| `unit/` | Pure functions, no DB, no HTTP (e.g. signature verifiers) | milliseconds |
| `integration/` | Full HTTP requests through the FastAPI app with a real database | fast |

## Running

```bash
uv run pytest                       # everything, SQLite in-memory (no setup needed)
uv run pytest tests/unit            # only unit tests
uv run pytest --cov                 # with coverage (CI requires >= 80%)
```

### Against PostgreSQL (what CI does)

```bash
docker compose up -d db
# PowerShell: $env:TAPAAL_TEST_DATABASE_URL="postgresql+asyncpg://tapaal:tapaal@localhost:5432/tapaal"
export TAPAAL_TEST_DATABASE_URL=postgresql+asyncpg://tapaal:tapaal@localhost:5432/tapaal
uv run pytest
```

> ⚠️ The Postgres test run **drops all tables** between tests. Never point it at a database you care about.

## Fixtures (see `conftest.py`)

- `client` — `httpx.AsyncClient` bound to the app, **already authenticated** with the admin key.
- `anon_client` — same app, **no** API key (use for ingest and auth-failure tests).
- `session` — an `AsyncSession` on the test database for direct setup/asserts.
- `make_source` — factory: `await make_source(slug="gh", signature_provider="github", signing_secret="...")`.

## Rules

- Every bug fix ships with a test that fails without the fix.
- Every new endpoint needs: happy path, validation error, auth failure, and not-found tests.
- No network calls to the outside world. Mock outgoing HTTP with `httpx.MockTransport`.
- Use `TEST_ADMIN_KEY` from `conftest.py`; never hard-code real secrets.

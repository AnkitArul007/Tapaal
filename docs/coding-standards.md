# Coding Standards

These are enforced by tooling where possible (ruff, mypy strict, pytest-cov). Where tooling can't,
reviewers enforce them.

## Python

- Python **3.12+**. Use modern syntax: `X | None`, `list[int]`, PEP 695 generics, `StrEnum`.
- **Type hints everywhere.** `mypy --strict` must pass. Avoid `Any` unless at a true boundary (JSON).
- **Formatting:** `ruff format` (line length 100). Don't argue with the formatter.
- **Linting:** `ruff check` with rules E, W, F, I, B, UP, S (bandit), SIM, RUF, N, ASYNC, C4, PT.
  Use `# noqa: <CODE>` only with a reason in a comment.
- **Async all the way:** routes, services and DB calls are `async`. Never call blocking I/O
  (`requests`, `time.sleep`, sync DB drivers) in async code — use `httpx.AsyncClient`, `asyncio.sleep`.
- **Naming:** `snake_case` functions/vars, `PascalCase` classes, `UPPER_SNAKE` constants. Modules are nouns.
- **Docstrings:** every module has a one-line docstring; public functions with non-obvious behavior get one.
  Explain *why*, not *what*.
- **No print().** Use `logging.getLogger(__name__)`.
- **Never log secrets or full payloads** at INFO or above.

## FastAPI

- Routes are thin: validate → call service → convert to schema. See [architecture.md](architecture.md).
- Always declare a return type annotation (FastAPI uses it as `response_model`).
- Use `Annotated[...]` dependencies from `api/deps.py` (`SessionDep`, `SettingsDep`, ...).
- Correct status codes: `201` create, `202` accepted-for-processing, `204` delete, `404`, `409`, `422`.
- List endpoints return `Page[T]` with `limit` (1–200, default 50) and `offset`.
- New management endpoints go under `/api/v1` (automatically protected by the API key).

## Database

- SQLAlchemy 2.0 typed style: `Mapped[...]` + `mapped_column(...)`.
- Primary keys are `uuid.UUID`. Timestamps are timezone-aware UTC (`db.base.utcnow`).
- JSON columns use `db.base.JSONType` (JSONB on Postgres).
- **Every model change ships with an Alembic migration** in the same PR. Never edit a migration
  that has been merged to `main` — add a new one.
- Indexes for every foreign key and every column you filter/sort on.

## Errors

- Services raise exceptions from `core/errors.py`. Add a new class there + a mapping in
  `main.py:ERROR_STATUS` if you need a new HTTP status.
- Error messages must not include secrets or raw payloads.

## Dependencies

- Add with `uv add <pkg>` (or `uv add --dev <pkg>`); commit `uv.lock`.
- Prefer the standard library. A new runtime dependency needs a sentence of justification in the PR.
- Licenses must be compatible with Apache-2.0 (MIT, BSD, Apache, ISC, PSF are fine; **no GPL/AGPL** runtime deps).

## Git

- Conventional Commits, small PRs, squash-merge. See [CONTRIBUTING.md](../CONTRIBUTING.md).

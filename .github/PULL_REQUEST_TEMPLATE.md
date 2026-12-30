## Summary

<!-- What does this PR change, and why? -->

- Task: `TASK-___` <!-- e.g. TASK-001 (move task file to tasks/done/ if completed) -->
- Closes: #<!-- GitHub issue number, if any -->

## Changes

-

## Checklist

- [ ] Scope matches the linked task / issue (unrelated findings noted as follow-ups)
- [ ] Layering respected (`routes → services → models`; no FastAPI imports in `services/`)
- [ ] Tests added/updated for happy path and error paths
- [ ] `uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov` passes locally
- [ ] Database model change includes a reviewed Alembic migration (or N/A)
- [ ] Security rules checked: constant-time compares, write-only secrets, no raw SQL (see `SECURITY.md`)
- [ ] Docs (`README.md`, `CHANGELOG.md` `[Unreleased]`, ADR if needed) updated

## AI assistance (optional)

<!-- If an AI coding agent helped write this PR, mention which tool and confirm you reviewed and tested all changes. -->

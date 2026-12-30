This repository's instructions for AI agents live in `AGENTS.md` at the repo root. Follow it,
especially the layering rules (routes → services → models), the security rules in `SECURITY.md`,
and the definition of done: `uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov`.

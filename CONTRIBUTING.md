# Contributing to Tapaal

Thanks for wanting to help! This guide gets you from zero to merged PR.

## Ground rules

- Be kind. We follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- Security problems go to [SECURITY.md](SECURITY.md), **never** to public issues.
- Small, focused PRs get reviewed fastest. One logical change per PR.
- Discuss big changes first (open an issue or a task file) before writing lots of code.

## 1. Find something to work on

1. Browse [`tasks/backlog/`](tasks/backlog/) and GitHub issues labelled `good first issue` / `help wanted`.
2. Comment on the issue (or open a draft PR) to claim it, so nobody duplicates work.
3. Move the task file to `tasks/in-progress/` and set `assignee` + `status` (see [tasks/README.md](tasks/README.md)).

## 2. Set up your environment

See [docs/development.md](docs/development.md). Short version:

```bash
uv sync
uv run pre-commit install
uv run pytest
```

## 3. Make your change

- Branch from `main`: `feat/<short-name>`, `fix/<short-name>`, `docs/<short-name>`, `chore/<short-name>`.
- Follow [docs/coding-standards.md](docs/coding-standards.md).
- Add or update tests ([tests/README.md](tests/README.md)). Coverage must stay ≥ 80%.
- Changed the database models? Add an Alembic migration ([skills/database-migration](skills/database-migration/SKILL.md)).
- User-visible change? Add a line under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md).
- Architectural decision? Add an ADR in [docs/adr/](docs/adr/).

## 4. Check before you push

```bash
uv run ruff format .
uv run ruff check .
uv run mypy
uv run pytest --cov
```

CI runs exactly these, plus the test suite against real PostgreSQL and a dependency audit.

## 5. Commit messages — Conventional Commits

```
feat(ingest): reject payloads larger than max_body_bytes
fix(signatures): use constant-time comparison for Stripe
docs: explain replay in README
test(sources): cover duplicate slug conflict
chore(deps): bump fastapi to 0.116
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `ci`, `build`.
Add `!` for breaking changes: `feat(api)!: rename source.slug to source.key`.

## 6. Open the pull request

- Fill in the PR template. Link the task/issue (`Closes #12`, `Task: TASK-003`).
- PRs need **1 approving review** from a maintainer (2 for security-sensitive areas, see
  [GOVERNANCE.md](GOVERNANCE.md)) and green CI.
- We **squash-merge**; the PR title becomes the commit message, so make it a good Conventional Commit.

## AI-assisted contributions

AI coding agents are welcome tools here. Agents must follow [AGENTS.md](AGENTS.md). As the human
submitting the PR **you are responsible** for every line: review it, run it, and understand it.
Mention significant AI assistance in the PR description.

## Licensing of contributions

By contributing, you agree your contributions are licensed under the project's
[Apache-2.0 license](LICENSE) (inbound = outbound). No CLA required.
Please sign off your commits (`git commit -s`) to certify the
[Developer Certificate of Origin](https://developercertificate.org/).

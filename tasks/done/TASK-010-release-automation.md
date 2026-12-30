---
id: TASK-010
title: Automate GHCR Docker image and PyPI Trusted Publisher releases
status: done
priority: P1
area: devops
assignee: Codex for Siddharth
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-010: Automate GHCR Docker image and PyPI Trusted Publisher releases

## Goal

Automatically build and publish a multi-arch Docker image to GitHub Container Registry (`ghcr.io`) and a Python package to PyPI whenever a `v*` git tag is pushed.

## Context

- Relevant files: `.github/workflows/`, `Dockerfile`, `pyproject.toml`, `skills/release/SKILL.md`

## Acceptance criteria

- [x] `.github/workflows/release.yml` triggered on `push: tags: ["v*"]`
- [x] Builds wheel + sdist via `uv build` and publishes to PyPI using OIDC Trusted Publishing (`pypa/gh-action-pypi-publish`, zero long-lived API tokens)
- [x] Builds `linux/amd64` + `linux/arm64` container image and pushes to `ghcr.io/<org>/tapaal` with semver tags
- [x] Generates GitHub Release notes or attaches provenance attestations
- [x] Update `skills/release/SKILL.md` and `README.md` Docker quick-start

## Out of scope

- Helm chart (can be a separate community repo or `charts/` folder later).

## Log

- 2026-12-30 — Codex: Added a manual release check without publishing. Verified actionlint, isolated wheel imports, Alembic head 0006, Ruff, mypy and 186 tests locally. AMD64 and ARM64 container checks require a Docker runner.

- 2026-12-30 — Codex: Added stable tag validation, GHCR multi-platform publishing, PyPI OIDC and generated release notes. Verified actionlint, lock and version checks, wheel and sdist contents, Ruff, mypy and 186 tests (89% coverage). Docker unavailable locally. No tag pushed or artifacts published.

- 2026-12-30 — Ankit: created backlog item.

## Follow-ups

- Configure PyPI Trusted Publisher once the `tapaal` project name is claimed on pypi.org.

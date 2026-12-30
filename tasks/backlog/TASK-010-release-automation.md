---
id: TASK-010
title: Automate GHCR Docker image and PyPI Trusted Publisher releases
status: backlog
priority: P1
area: devops
assignee:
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

- [ ] `.github/workflows/release.yml` triggered on `push: tags: ["v*"]`
- [ ] Builds wheel + sdist via `uv build` and publishes to PyPI using OIDC Trusted Publishing (`pypa/gh-action-pypi-publish`, zero long-lived API tokens)
- [ ] Builds `linux/amd64` + `linux/arm64` container image and pushes to `ghcr.io/<org>/tapaal` with semver tags
- [ ] Generates GitHub Release notes or attaches provenance attestations
- [ ] Update `skills/release/SKILL.md` and `README.md` Docker quick-start

## Out of scope

- Helm chart (can be a separate community repo or `charts/` folder later).

## Log

- 2026-12-30 — Ankit: created backlog item.

## Follow-ups

- Configure PyPI Trusted Publisher once the `tapaal` project name is claimed on pypi.org.

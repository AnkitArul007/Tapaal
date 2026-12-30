---
id: TASK-012
title: Complete public GitHub launch checklist
status: blocked
priority: P0
area: docs
assignee: Ankit
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-012: Complete public GitHub launch checklist

## Goal

Replace all placeholder handles/emails and configure GitHub repository settings so Tapaal is ready for public contributors and open-source maintainer program applications.

## Context

- Relevant files: `MAINTAINERS.md`, `.github/CODEOWNERS`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `IMPRINT.md`, `pyproject.toml`, `README.md`

## Acceptance criteria

- [ ] Create GitHub organization / repo (e.g. `tapaal-dev/tapaal`) and update repo URLs if different
- [ ] Replace `@*-github-handle` in `MAINTAINERS.md` and `.github/CODEOWNERS` with real GitHub usernames of Ankit, Rahul, Saket, Anshu, and Siddharth
- [ ] Replace placeholder emails in `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `IMPRINT.md` (and legal name/city in `IMPRINT.md`)
- [ ] Enable **Private vulnerability reporting** and **Discussions** in GitHub repo settings
- [ ] Add branch protection on `main`: require PR, 1 approval, CODEOWNERS review, and green CI status checks
- [ ] Open GitHub Issues for `TASK-001` through `TASK-011` and label beginner-friendly ones `good first issue` / `help wanted`

## Out of scope

- Product Hunt / Hacker News launch post.

## Log

- 2026-12-30 — Ankit: created launch checklist.
- 2026-12-30 — Blocked: remaining checklist items require confirmed maintainer GitHub usernames, contact/legal details, and authorized GitHub organization/repository administration. No identities or legal details were inferred.

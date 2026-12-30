---
id: TASK-NNN
title: Short imperative title
status: backlog        # backlog | in-progress | blocked | done
priority: P2           # P0 | P1 | P2 | P3
area: core-api         # core-api | delivery | security | data | devops | docs
assignee:              # name (agents: "<agent> for <human>")
depends_on: []         # e.g. [TASK-001]
issue:                 # GitHub issue number, optional
created: YYYY-MM-DD
updated: YYYY-MM-DD
---

# TASK-NNN: Short imperative title

## Goal

One or two sentences: what and why, from the user's point of view.

## Context

- Relevant files: `src/tapaal/...`
- Relevant docs/ADRs/skills: `docs/adr/...`, `skills/...`

## Acceptance criteria

- [ ] Observable, testable outcome 1
- [ ] Observable, testable outcome 2
- [ ] Tests added; `uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov` passes
- [ ] CHANGELOG `[Unreleased]` + docs updated

## Out of scope

- Things explicitly not part of this task.

## Implementation notes

Optional hints, design sketch, open questions.

## Log

- YYYY-MM-DD — name: note

## Follow-ups

- Anything discovered that should become a new task.

---
name: work-on-a-task
description: The end-to-end workflow for picking up a task from tasks/, implementing it, and handing it off. Use at the start of any piece of work.
---

# Work on a task

## 1. Pick or create the task

- Look in `tasks/in-progress/` first — is someone (or you) already on it?
- Otherwise choose from `tasks/backlog/`, respecting `depends_on` (dependencies must be in `done/`).
- No task for your work? Copy `tasks/TEMPLATE.md` to `tasks/backlog/TASK-NNN-short-name.md`
  using the next free number (check all three folders).

## 2. Claim it

- `git mv tasks/backlog/TASK-NNN-*.md tasks/in-progress/`
- Set `status: in-progress`, `assignee: <name>` (agents: `<agent> for <human>`), and `updated`.
- Create a branch: `feat/task-NNN-short-name` (or `fix/…`).

## 3. Understand before coding

- Re-read the task's **Acceptance criteria**. If they're ambiguous, ask — write the question in the
  task's Log section and stop if no human is available.
- Read the files listed under **Context** and the relevant skill(s).

## 4. Implement in small steps

- Write/adjust tests alongside code (see `skills/write-tests`).
- Tick the checklist in the task file as you go; add short dated notes to **Log** for decisions.
- Discovered unrelated work? Add it to **Follow-ups**, don't do it now.

## 5. Verify (definition of done)

```bash
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest --cov
```

Also: CHANGELOG `[Unreleased]` updated for user-visible changes; docs updated; migration added if models changed.

## 6. Hand off

- Move the file to `tasks/done/` **in the same PR** that completes it, set `status: done`.
- If only partly done, leave it in `in-progress/` with a clear Log entry: what's done, what's next.
- Open a PR using the template; reference `Task: TASK-NNN`; request review from the area owner (MAINTAINERS.md).

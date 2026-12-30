# Tasks — the work board

This folder is a lightweight, git-versioned kanban board that both humans and AI agents can read.
GitHub Issues are great for discussion; **task files are the precise spec** an agent works from.

```
tasks/
  TEMPLATE.md      copy this to create a task
  backlog/         ready to pick up (respect depends_on)
  in-progress/     someone is actively working on it (assignee set)
  done/            completed — kept as history
```

## Lifecycle

1. **Create:** copy `TEMPLATE.md` → `backlog/TASK-NNN-short-kebab-name.md` with the next free number
   across all folders. Fill in Goal, Context, Acceptance criteria.
2. **Start:** `git mv` to `in-progress/`, set `status`, `assignee`, `updated`. Optionally open a GitHub
   issue and put its number in `issue:`.
3. **Work:** tick checklist items, add dated notes to **Log**.
4. **Finish:** `git mv` to `done/` in the PR that completes it; set `status: done`.

Rules: one task = one PR where possible. Keep tasks small (≤ ~2 days of work); split big ones.
Never delete task files — history matters.

## Priorities

`P0` critical/blocking · `P1` next release · `P2` nice to have · `P3` someday.

## Current board

| Task | Title | Priority | Area / suggested owner | Depends on |
|---|---|---|---|---|
| [TASK-001](done/TASK-001-destinations.md) | Destinations per source ✅ | P1 | Delivery — Saket | — |
| [TASK-002](done/TASK-002-delivery-worker.md) | Delivery worker with retries ✅ | P1 | Delivery — Saket | 001 |
| [TASK-003](done/TASK-003-replay-endpoint.md) | Replay an event ✅ | P1 | Core API — Rahul | 002 |
| [TASK-004](done/TASK-004-encrypt-secrets.md) | Encrypt signing secrets at rest ✅ | P1 | Security — Anshu | — |
| [TASK-005](done/TASK-005-event-retention.md) | Event retention & cleanup ✅ | P2 | Data — Siddharth | — |
| [TASK-006](done/TASK-006-ingest-rate-limit.md) | Rate limiting on ingest ✅ | P2 | Security — Anshu | — |
| [TASK-007](backlog/TASK-007-more-providers.md) | Razorpay, Shopify, Slack, Standard Webhooks | P2 | Security — Anshu | — |
| [TASK-008](backlog/TASK-008-cli-listen.md) | `tapaal listen` CLI | P2 | Core API — Rahul | 002 |
| [TASK-009](backlog/TASK-009-structured-logging.md) | Structured JSON logging + request IDs | P2 | DevOps — Siddharth | — |
| [TASK-010](backlog/TASK-010-release-automation.md) | Docker image (GHCR) + PyPI release workflow | P1 | DevOps — Siddharth | — |
| [TASK-011](done/TASK-011-event-search.md) | Event search & filtering ✅ | P2 | Core API — Rahul | — |
| [TASK-012](backlog/TASK-012-launch-checklist.md) | Public launch checklist (blocked) | P0 | Lead — Ankit | — |

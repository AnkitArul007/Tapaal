# Architecture Decision Records

An ADR records one significant decision: the context, the decision, and its consequences.

- Name: `NNNN-short-title.md` (next free number).
- Copy [`template.md`](template.md).
- Status: `Proposed` → `Accepted` (or `Rejected`) → possibly `Superseded by NNNN`.
- Never rewrite an accepted ADR; write a new one that supersedes it.

| # | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-tech-stack.md) | Python, FastAPI, PostgreSQL, SQLAlchemy | Accepted |
| [0003](0003-postgres-as-queue.md) | Use PostgreSQL as the delivery queue | Accepted |
| [0004](0004-store-and-flag-signatures.md) | Store-and-flag invalid signatures by default | Accepted |

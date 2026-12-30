# 0004. Store-and-flag invalid signatures by default

- **Status:** Accepted
- **Date:** 2026-12-30
- **Deciders:** Ankit, Anshu

## Context

A misconfigured secret would cause every real webhook to be rejected and lost — the exact problem
Tapaal exists to solve. But accepting unsigned data blindly is risky.

## Decision

By default, events with `invalid`/`missing` signatures are **stored and flagged**
(`signature_status`). Sources can opt in to `reject_invalid_signatures=true` to return `401` and
store nothing. Forwarding (v0.2) will **not** forward events whose status is `invalid`/`missing`
unless explicitly configured.

## Consequences

Operators can debug secret mismatches from stored events. Storage could be filled by junk
requests to a known slug — mitigated by rate limiting (TASK-006) and retention (TASK-005).

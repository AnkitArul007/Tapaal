---
name: review-pr
description: Checklist for reviewing a pull request in Tapaal, for human maintainers and AI review agents.
---

# Review a pull request

## 1. Context

- Read the PR description and linked task (`tasks/…/TASK-NNN`) — does the PR do what the
  acceptance criteria say, and **only** that?
- Check CI is green. Don't review style that ruff already enforces.

## 2. Checklist

**Correctness**
- [ ] Logic is right, including edge cases (empty, huge, unicode, concurrent requests)
- [ ] Errors map to correct HTTP codes via `core/errors.py`
- [ ] Async code never blocks (no sync I/O, no `time.sleep`)

**Architecture**
- [ ] Layering respected: routes thin, services framework-free, models only in models/
- [ ] No unnecessary new dependency; licence compatible
- [ ] Significant decision → ADR present

**Security** (see SECURITY.md)
- [ ] Constant-time comparisons; secrets write-only and not logged
- [ ] New public endpoint? Justified + security owner reviewed
- [ ] Outgoing HTTP guarded against SSRF, with timeouts
- [ ] No raw SQL string formatting

**Data**
- [ ] Model change has a migration; migration reviewed (renames, NOT NULL, locks)

**Tests & docs**
- [ ] Tests cover happy path + error paths; bug fixes have regression tests
- [ ] CHANGELOG, README/API table, architecture docs updated as needed
- [ ] Task file moved/updated

## 3. Giving feedback

- Prefix comments: **blocking:**, **suggestion:**, **nit:**, **question:**.
- Explain *why*; link to the standard/ADR. Be kind — we're friends building something together.
- Approve when only nits remain. Security-sensitive areas need 2 approvals (GOVERNANCE.md).

---
id: TASK-007
title: Add Razorpay, Shopify, Slack, and Standard Webhooks signature verifiers
status: backlog
priority: P2
area: security
assignee:
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-007: Add Razorpay, Shopify, Slack, and Standard Webhooks signature verifiers

## Goal

Support common Indian and global SaaS webhook providers out of the box so users don't have to write custom signature verification.

## Context

- Relevant files: `src/tapaal/signatures/`, `src/tapaal/models/source.py`, `tests/unit/test_signatures.py`
- Relevant docs/ADRs/skills: `skills/add-signature-provider/SKILL.md`, `SECURITY.md`

## Acceptance criteria

- [ ] `razorpay`: `X-Razorpay-Signature` (hex HMAC-SHA256 of raw body)
- [ ] `shopify`: `X-Shopify-Hmac-Sha256` (base64 HMAC-SHA256 of raw body)
- [ ] `slack`: `X-Slack-Signature` + `X-Slack-Request-Timestamp` (`v0:<ts>:<body>`, 5-minute replay window)
- [ ] `standard_webhooks` (Svix): `webhook-id`, `webhook-timestamp`, `webhook-signature` (`v1,<base64>`, `whsec_` base64 secret prefix, 5-minute window)
- [ ] All comparisons use `constant_time_equals`; official test vectors included in `tests/unit/test_signatures.py`
- [ ] README + CHANGELOG updated; 2 maintainer reviews including Security owner (Anshu)

## Out of scope

- Asymmetric / Ed25519 signatures (can be a separate task for Discord / Standard Webhooks `v1a`).

## Log

- 2026-12-30 — Ankit: created backlog item; great candidate to split into 4 `good first issue` sub-PRs for external contributors!

## Follow-ups

- Ed25519 verifier support (Discord, Svix asymmetric).

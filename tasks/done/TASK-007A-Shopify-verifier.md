
---
id: TASK-007
title: Add Shopify webhook signature verifier
status: done
priority: P2
area: security
assignee: rah14
depends_on: TASK-007
issue: 5
created: 2026-12-30
updated: 2026-12-30
---

# TASK-007: Add Shopify webhook signature verifier

## Goal

Add native Shopify webhook signature verification using Base64-encoded HMAC-SHA256 so Tapaal can securely validate incoming Shopify webhook requests.

## Context

- Parent task: TASK-007 (Additional webhook signature providers)
- GitHub issue: #5
- Relevant files:
  - `src/tapaal/signatures/shopify.py`
  - `src/tapaal/signatures/__init__.py`
  - `src/tapaal/models/source.py`
  - `tests/unit/test_signatures.py`

## Acceptance criteria

- [x] Add `shopify` to the `SignatureProvider` enum.
- [x] Implement Shopify HMAC-SHA256 signature verification.
- [x] Support the `X-Shopify-Hmac-Sha256` header.
- [x] Use the original raw webhook request body for signature calculation.
- [x] Support Base64-encoded HMAC-SHA256 signatures.
- [x] Use `constant_time_equals` for signature comparison.
- [x] Handle missing headers and malformed signatures.
- [x] Register Shopify in the `VERIFIERS` registry.
- [x] Add unit tests covering valid signatures, incorrect secrets, tampered payloads, missing headers and malformed signatures.
- [x] Add raw request body verification test coverage.
- [x] Add provider dispatch test coverage.
- [x] Update README with Shopify signature verification support.
- [x] Update CHANGELOG under `[Unreleased]`.
- [x] Verify formatting, linting, type checking and the complete test suite successfully.

## Out of scope

- Razorpay webhook signature verification.
- Slack webhook signature verification.
- Standard Webhooks (Svix) signature verification.
- Database schema or migration changes.
- Changes to existing signature provider behaviour.

## Implementation notes

- Followed the existing signature verifier implementation patterns.
- Used the original raw request body bytes for HMAC calculation.
- Used Base64 encoding for the calculated HMAC-SHA256 signature.
- Validated Base64 signature format and expected digest length.
- Used constant-time comparison to avoid timing-based signature comparison vulnerabilities.
- No additional dependencies or database migrations were introduced.

## Log

- 2026-12-30 — rah14: Implemented Shopify webhook signature verification.
- 2026-12-30 — rah14: Added unit tests covering valid and invalid signature scenarios.
- 2026-12-30 — rah14: Added provider dispatch test coverage.
- 2026-12-30 — rah14: Updated README and CHANGELOG.

## Follow-ups

- None.

---
id: TASK-007
title: Additional webhook signature providers
status: in-progress
priority: P2
area: security
assignee: rah14
depends_on: []
issue: 4
created: 2026-12-30
updated: 2026-12-30
---

# TASK-007: Additional webhook signature providers

## Goal

Add support for additional webhook signature providers to Tapaal, allowing users to securely verify webhook signatures from popular platforms.

## Acceptance criteria

### Razorpay

- [x] Implement Razorpay HMAC-SHA256 signature verification.
- [x] Support `X-Razorpay-Signature` header.
- [x] Use raw request body for signature calculation.
- [x] Support hexadecimal signature encoding.
- [x] Use constant-time signature comparison.
- [x] Register Razorpay in the signature provider registry.
- [x] Add unit tests covering valid and invalid signatures.
- [x] Add official Razorpay test vector.
- [x] Update README and CHANGELOG.

### Shopify

- [ ] Implement Shopify HMAC-SHA256 signature verification.
- [ ] Support Base64 signature encoding.
- [ ] Add unit tests and official test vectors.
- [ ] Update README and CHANGELOG.

### Slack

- [ ] Implement Slack versioned signature verification.
- [ ] Support timestamp validation and replay protection.
- [ ] Add unit tests and official test vectors.
- [ ] Update README and CHANGELOG.

### Standard Webhooks (Svix)

- [ ] Implement Standard Webhooks signature verification.
- [ ] Support versioned signatures and secret decoding.
- [ ] Add timestamp validation and replay protection.
- [ ] Add unit tests and official test vectors.
- [ ] Update README and CHANGELOG.

## Log

- 2026-12-30 — Razorpay implementation completed under GitHub Issue #4.
- Remaining providers will be implemented and submitted through separate pull requests.

## Follow-ups

- Shopify signature verification.
- Slack signature verification.
- Standard Webhooks signature verification.
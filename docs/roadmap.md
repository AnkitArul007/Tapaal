# Roadmap

Status: ✅ done · 🚧 in progress · 📋 planned. Each item links to a task in [`tasks/`](../tasks/).

## v0.1 — "Inbox" (current)

- ✅ Sources CRUD, public ingest endpoint, event storage
- ✅ Signature verification: GitHub, Stripe, generic HMAC
- ✅ Events list/get API
- ✅ CI, Docker, migrations, governance docs

## v0.2 — "Relay"

- ✅ Destinations per source — TASK-001
- ✅ Delivery worker with retries + exponential backoff (Postgres queue) — TASK-002
- ✅ Replay an event — TASK-003
- ✅ SSRF protection for outgoing requests (part of TASK-002)

## v0.3 — "Production-ready"

- ✅ Encrypt signing secrets at rest — TASK-004
- ✅ Event retention / cleanup — TASK-005
- ✅ Rate limiting on ingest — TASK-006
- 📋 Structured JSON logs + request IDs — TASK-009
- 📋 Docker image on GHCR + PyPI release workflow — TASK-010

## v0.4 — "Ecosystem"

- 📋 More providers: Razorpay, Shopify, Slack, Standard Webhooks (Svix) — TASK-007
- 📋 `tapaal` CLI: `tapaal listen --forward http://localhost:3000` — TASK-008
- 📋 Event search & filtering (by header, JSON path, date range) — TASK-011

## Later / ideas

- Per-user API keys and roles
- Transformations (rewrite payload before forwarding)
- Fan-out rules (route by event type)
- Prometheus metrics
- Minimal web dashboard (separate repo, community-driven)

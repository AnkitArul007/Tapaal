# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) · Versioning: [SemVer](https://semver.org/).

## [Unreleased]

### Added
- Tag-triggered releases to GHCR (AMD64 and ARM64) and PyPI with generated GitHub Release notes (TASK-010).
- Manual release checks build and test the Python package and both container platforms without publishing.
- JSON or text logging with `X-Request-ID` correlation on HTTP responses and logs (TASK-009).
- Project scaffolding: governance docs, agent guide (`AGENTS.md`), skills, task board, CI.
- Sources: create, list, get, update, delete via `/api/v1/sources`.
- Public ingest endpoint `/in/{slug}` storing method, headers, query, body and client IP.
- Signature verification for GitHub, Stripe and generic HMAC-SHA256; optional strict rejection.
- Events API: list (filter by source) and get full event.
- Health (`/health`) and readiness (`/health/ready`) probes.
- PostgreSQL schema with Alembic migration `0001`.
- Destinations per source: CRUD via `/api/v1/sources/{id}/destinations` and `/api/v1/destinations/{id}`, SSRF URL/IP validation (`TAPAAL_ALLOW_PRIVATE_DESTINATIONS`), and Alembic migration `0002` (`TASK-001`).
- Postgres-backed delivery worker (`SELECT ... FOR UPDATE SKIP LOCKED`), atomic delivery queueing on ingest, exponential backoff with jitter, connect-time DNS SSRF & redirect protection, delivery inspection endpoints (`/api/v1/events/{id}/deliveries`, `/api/v1/deliveries/{id}`), standalone worker entrypoint (`python -m tapaal.worker`), and Alembic migration `0003` (`TASK-002`).
- Manual event replay endpoint `POST /api/v1/events/{id}/replay` supporting destination subsets and `force: true` for flagged signatures (`TASK-003`).
- Authenticated Fernet encryption at rest (`EncryptedString`) for `sources.signing_secret` with `TAPAAL_ENCRYPTION_KEYS` multi-key rotation, Alembic migration `0004`, and runtime dependency `cryptography` (Apache-2.0/BSD-3-Clause) (`TASK-004`).
- Configurable event retention (`TAPAAL_DEFAULT_RETENTION_DAYS`, per-source `retention_days`), bounded batch deletion, `python -m tapaal.cli prune`, and Alembic migration `0005` (`TASK-005`).
- Per-source token-bucket rate limiting on `/in/{slug}` (`TAPAAL_INGEST_RPS`, `TAPAAL_INGEST_BURST`, per-source overrides, `429` with `Retry-After`) and Alembic migration `0006` (`TASK-006`).
- Razorpay webhook signature verification using HMAC-SHA256 and the `X-Razorpay-Signature` header.
- Shopify webhook signature verification using Base64-encoded HMAC-SHA256 and the `X-Shopify-Hmac-Sha256` header.
---
id: TASK-004
title: Encrypt source signing secrets at rest
status: done
priority: P1
area: security
assignee: AI agent for Ankit
depends_on: []
issue:
created: 2026-12-30
updated: 2026-12-30
---

# TASK-004: Encrypt source signing secrets at rest

## Goal

Encrypt `sources.signing_secret` in PostgreSQL using an application encryption key (`TAPAAL_ENCRYPTION_KEY`) so a database dump or read-only SQL leak does not expose provider webhook secrets.

## Context

- Relevant files: `src/tapaal/models/source.py`, `src/tapaal/core/config.py`, `src/tapaal/core/security.py`, `SECURITY.md`
- Relevant docs/ADRs/skills: `SECURITY.md`, `skills/database-migration/SKILL.md`

## Acceptance criteria

- [x] Authenticated symmetric encryption (e.g. Fernet / AES-GCM via `cryptography`, Apache-2.0/BSD dual-licensed — justify runtime dependency in PR)
- [x] Key rotation support: accept comma-separated `TAPAAL_ENCRYPTION_KEYS` where first key encrypts and all keys can decrypt
- [x] Transparent SQLAlchemy `TypeDecorator` or service-layer encryption with migration/backfill notes
- [x] Secrets still never appear in `SourceRead`, logs, or exception messages
- [x] Unit tests for encrypt/decrypt/key-rotation + integration tests verifying DB column stores ciphertext
- [x] Update `SECURITY.md` Known Limitations and `.env.example`

## Out of scope

- KMS / HashiCorp Vault integration (can be a future provider plugin).

## Log

- 2026-12-30 — Ankit: created backlog item (resolves TODO in `models/source.py`).
- 2026-12-30 — AI agent for Ankit: added `cryptography` (Apache-2.0/BSD-3-Clause, standard audited Python cryptographic primitives), `EncryptedString` `MultiFernet` column encryption, migration `0004`, and unit + raw-SQL integration tests.

## Follow-ups

- CLI command to re-encrypt existing rows with a new primary key.

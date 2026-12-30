# Security Policy

Tapaal handles third-party webhook payloads, which often contain personal and financial data.
We take security seriously.

## Supported versions

| Version | Supported |
|---|---|
| `main` / latest `0.x` release | ✅ |
| older `0.x` releases | ❌ |

## Reporting a vulnerability

**Please do not open a public GitHub issue for security problems.**

1. Use GitHub's **[Private vulnerability reporting](https://github.com/tapaal-dev/tapaal/security/advisories/new)**
   (Security tab → "Report a vulnerability"), or
2. Email **security@tapaal.dev** *(placeholder — replace before launch)*.

Include: affected version/commit, steps to reproduce, impact, and any suggested fix.

### What to expect

| Step | Target time |
|---|---|
| Acknowledgement | within 3 days |
| Initial assessment | within 7 days |
| Fix for critical/high issues | within 30 days |
| Public advisory + credit | after a fix is released |

We follow coordinated disclosure and will credit you in the advisory unless you prefer otherwise.

## Scope

In scope: this repository's code, default configuration, Docker image, and CI workflows.
Out of scope: vulnerabilities in your own deployment configuration, DoS via unrealistic traffic
volume, and issues in third-party dependencies already publicly disclosed (report those upstream).

## Security design — rules every contributor (human or AI) must follow

1. **Signatures** are compared with `hmac.compare_digest` only — never `==`.
2. **Secrets are write-only**: `signing_secret` and API keys must never appear in API responses,
   logs, exceptions, or error messages.
3. **No secrets in the repo.** Use environment variables; `.env` is git-ignored; `gitleaks` runs in pre-commit.
4. **Validate all input** with Pydantic schemas; enforce size limits (`TAPAAL_MAX_BODY_BYTES`).
5. **SQL only via SQLAlchemy** expressions — never build SQL with f-strings or `%` formatting.
6. **Outgoing requests** (forwarding, upcoming) must guard against SSRF: block private/loopback/link-local
   addresses by default, set timeouts, and never follow redirects to blocked ranges.
7. **Management API** (`/api/v1/*`) always requires authentication. Only `/in/*` and `/health*` are public.
8. **Dependencies** are pinned via `uv.lock`, audited in CI (`pip-audit`), and updated by Dependabot.
9. Changes touching `core/security.py`, `core/crypto.py`, `core/ssrf.py`, `core/ratelimit.py`, `signatures/`, or auth flows need **2 maintainer approvals**.

## Operational notes & current limitations

- **Encryption at rest:** `sources.signing_secret` is encrypted in PostgreSQL with Fernet (`TAPAAL_ENCRYPTION_KEYS`). Rotate keys with zero downtime by prepending a new key (`new_key,old_key`).
- **Rate limiting:** `/in/{slug}` enforces a per-source token-bucket rate limit (`TAPAAL_INGEST_RPS` / `TAPAAL_INGEST_BURST`, overrideable per source). Buckets live in process memory, so running `N` Uvicorn worker processes permits up to `N × rps` aggregate throughput unless fronted by a shared reverse-proxy limiter.
- **API keys:** Single shared admin API key; per-user keys and roles are on the roadmap.

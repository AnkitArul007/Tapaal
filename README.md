<div align="center">

# 📮 Tapaal

**A self-hosted webhook inbox and relay.**
Receive, verify, store, inspect, replay and forward webhooks — on your own infrastructure.

[![CI](https://github.com/tapaal-dev/tapaal/actions/workflows/ci.yml/badge.svg)](https://github.com/tapaal-dev/tapaal/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-2.1-4baaaa.svg)](CODE_OF_CONDUCT.md)

</div>

> *Tapaal* (टपाल) means "post / mail" in Hindi and Marathi. Tapaal is a post office for your webhooks.

---

## Why?

Webhooks are fire-and-forget. If your app is down, deploying, or buggy when Stripe/GitHub/Razorpay
calls, the event is often **lost**, and debugging means digging through provider dashboards.

Tapaal sits in front of your app and gives every integration a stable URL that:

- ✅ **Never drops a webhook** — every request is stored verbatim (headers, body, query) in PostgreSQL.
- ✅ **Verifies signatures** — GitHub, Stripe, Razorpay, Shopify, and generic HMAC-SHA256 out of the box; flag or reject.
- ✅ **Lets you inspect** every event through a REST API.
- ✅ **Forwards** to one or more destinations with retries and exponential backoff.
- ✅ **Replays** any past event on demand — perfect after a bug fix.
- 🚧 **Local tunnel CLI** — `tapaal listen` to stream events to `localhost`.

Hosted alternatives exist (Hookdeck, Svix, webhook.site) — Tapaal is the **free, open-source,
self-hosted** option where sensitive payloads never leave your servers.

See the [roadmap](docs/roadmap.md) for what's coming.

## Quick start

### With Docker (recommended)

```bash
git clone https://github.com/tapaal-dev/tapaal.git
cd tapaal
docker compose up --build
```

To use a published image instead, run the following from the cloned repository in
Bash. Replace `0.1.0` with a [published release](https://github.com/tapaal-dev/tapaal/releases)
without the leading `v`. Until the first image is published, use the source build above.

```bash
docker compose -f docker-compose.yml -f - up --no-build --pull always <<'YAML'
services:
  api:
    image: ghcr.io/tapaal-dev/tapaal:0.1.0
YAML
```

Both options use the local development database and example admin key. For production,
set your own credentials and encryption keys. Images support Linux on AMD64 and ARM64.

API is now at http://localhost:8000 — interactive docs at http://localhost:8000/docs.

### Try it

```bash
# 1. Create a source (inbox)
curl -X POST http://localhost:8000/api/v1/sources \
  -H "X-API-Key: dev-admin-key-change-me-please" \
  -H "Content-Type: application/json" \
  -d '{"name": "My GitHub repo", "slug": "my-repo", "signature_provider": "github", "signing_secret": "my-webhook-secret"}'

# 2. Point your provider at:  http://<your-host>:8000/in/my-repo
#    ...or simulate one:
curl -X POST http://localhost:8000/in/my-repo -d '{"hello": "world"}'

# 3. Inspect what arrived
curl http://localhost:8000/api/v1/events -H "X-API-Key: dev-admin-key-change-me-please"
```

### Without Docker (for development)

Requires [uv](https://docs.astral.sh/uv/) and a running PostgreSQL. See [docs/development.md](docs/development.md).

```bash
uv sync
cp .env.example .env          # then edit values
uv run alembic upgrade head
uv run uvicorn tapaal.main:app --reload
```

## Configuration

All settings are environment variables (see [`.env.example`](.env.example)):

| Variable | Default | Description |
|---|---|---|
| `TAPAAL_DATABASE_URL` | `postgresql+asyncpg://tapaal:tapaal@localhost:5432/tapaal` | Async SQLAlchemy URL |
| `TAPAAL_ADMIN_API_KEY` | *(required, ≥16 chars)* | Key for the `X-API-Key` header on `/api/v1/*` |
| `TAPAAL_ENCRYPTION_KEYS` | *(required in prod)* | Comma-separated Fernet keys for encrypting `signing_secret` at rest (first encrypts, all decrypt) |
| `TAPAAL_MAX_BODY_BYTES` | `1048576` | Max webhook body size (larger → `413`) |
| `TAPAAL_INGEST_RPS` | `50` | Default per-source ingest rate limit (requests/sec per worker process; `0` disables) |
| `TAPAAL_INGEST_BURST` | `100` | Default per-source ingest token-bucket burst size |
| `TAPAAL_DEFAULT_RETENTION_DAYS` | `30` | Default days to keep events before `python -m tapaal.cli prune` (`0` disables) |
| `TAPAAL_ALLOW_PRIVATE_DESTINATIONS` | `false` | Allow private/loopback destination URLs (local dev only) |
| `TAPAAL_WORKER_ENABLED` | `true` | Run embedded delivery worker in API process |
| `TAPAAL_WORKER_BATCH_SIZE` | `25` | Max deliveries claimed per worker batch |
| `TAPAAL_WORKER_POLL_SECONDS` | `1.0` | Worker idle poll interval in seconds |
| `TAPAAL_ENV` | `development` | `production` disables `/docs` |
| `TAPAAL_LOG_LEVEL` | `INFO` | Python log level |
| `TAPAAL_LOG_FORMAT` | `json` in production, otherwise `text` | Console log format for API, worker and CLI |

## API overview

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `POST/PUT/PATCH` | `/in/{slug}` | signature (optional) | Receive a webhook |
| `GET` | `/health`, `/health/ready` | — | Liveness / readiness |
| `POST, GET` | `/api/v1/sources` | API key | Create / list sources |
| `GET, PATCH, DELETE` | `/api/v1/sources/{id}` | API key | Manage a source |
| `POST, GET` | `/api/v1/sources/{id}/destinations` | API key | Create / list destinations for a source |
| `GET, PATCH, DELETE` | `/api/v1/destinations/{id}` | API key | Manage a destination |
| `GET` | `/api/v1/events?source_id=` | API key | List events |
| `GET` | `/api/v1/events/{id}` | API key | Full event incl. headers & body |
| `POST` | `/api/v1/events/{id}/replay` | API key | Replay an event to all active or selected destinations |
| `GET` | `/api/v1/events/{id}/deliveries` | API key | List delivery attempts for an event |
| `GET` | `/api/v1/deliveries/{id}` | API key | Inspect a single delivery |

Full OpenAPI spec at `/docs` when running.

## Project layout

```
src/tapaal/      application code (api → services → models)
tests/           unit + integration tests
migrations/      Alembic database migrations
docs/            architecture, standards, ADRs, roadmap
skills/          step-by-step playbooks for humans and AI agents
tasks/           the work board: backlog → in-progress → done
AGENTS.md        start here if you are an AI coding agent
```

## Contributing

We love contributions! Start with [CONTRIBUTING.md](CONTRIBUTING.md), pick something from
[`tasks/backlog/`](tasks/backlog/) or an issue labelled `good first issue`, and say hi.

Please read our [Code of Conduct](CODE_OF_CONDUCT.md). Found a security issue? **Don't open an
issue** — follow [SECURITY.md](SECURITY.md).

## Team

Tapaal is maintained by a small group of developers — see [MAINTAINERS.md](MAINTAINERS.md) and
[GOVERNANCE.md](GOVERNANCE.md).

## License

[Apache License 2.0](LICENSE) — free to use, modify, and distribute, including commercially.

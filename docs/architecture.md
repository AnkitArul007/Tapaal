# Architecture

## Big picture

```mermaid
flowchart LR
    P["Webhook provider<br/>(GitHub, Stripe, ...)"] -->|POST /in/slug| I[Ingest route]
    I --> V[Signature verifier]
    V --> DB[(PostgreSQL)]
    U["Operator / CLI"] -->|X-API-Key| M["Management API<br/>/api/v1/*"]
    M --> DB
    DB -->|FOR UPDATE SKIP LOCKED| W[Delivery worker]
    W -->|retries + backoff| D["Destination(s)<br/>your app"]
```

## Layers (strict, top to bottom)

| Layer | Path | Responsibility | May import |
|---|---|---|---|
| Routes | `src/tapaal/api/routes/` | HTTP only: parse request, call a service, map to response schema | services, schemas, deps |
| Schemas | `src/tapaal/schemas/` | Pydantic request/response models (the public API contract) | models (enums only) |
| Services | `src/tapaal/services/` | Business logic, transactions. **No FastAPI imports.** Raise `core.errors` exceptions | models, signatures, core |
| Signatures | `src/tapaal/signatures/` | Pure functions verifying provider signatures | core, models (enums) |
| Models | `src/tapaal/models/` | SQLAlchemy ORM tables | db |
| DB | `src/tapaal/db/` | Base class, engine, session | core |
| Core | `src/tapaal/core/` | Config, security deps, errors, logging | — |

Rules:
- Routes never touch the ORM directly with queries — they call services.
- Services never raise `HTTPException`; `main.py` maps domain errors (`NotFoundError` → 404,
  `ConflictError` → 409, `PayloadTooLargeError` → 413, `SignatureRejectedError` → 401).
- Every ORM model must be imported in `models/__init__.py` (Alembic needs it).

## Data model

```mermaid
erDiagram
    SOURCES ||--o{ EVENTS : receives
    SOURCES ||--o{ DESTINATIONS : forwards_to
    EVENTS ||--o{ DELIVERIES : enqueues
    DESTINATIONS ||--o{ DELIVERIES : targets
    SOURCES {
        uuid id PK
        string name
        string slug UK "public URL: /in/slug"
        string signature_provider "none|github|stripe|hmac_sha256"
        text signing_secret "Fernet ciphertext, write-only"
        bool reject_invalid_signatures
        int retention_days "nullable override"
        float ingest_rps "nullable override"
        int ingest_burst "nullable override"
        bool is_active
    }
    DESTINATIONS {
        uuid id PK
        uuid source_id FK
        string url
        jsonb custom_headers
        int timeout_seconds
        int max_attempts
        bool is_active
    }
    EVENTS {
        uuid id PK
        uuid source_id FK
        string method
        jsonb headers
        jsonb query_params
        bytes body
        string signature_status "not_checked|valid|invalid|missing"
        timestamptz received_at
    }
    DELIVERIES {
        uuid id PK
        uuid event_id FK
        uuid destination_id FK
        string status "pending|in_flight|succeeded|failed"
        int attempt
        timestamptz next_attempt_at
        int last_status_code
        string last_error
        timestamptz delivered_at
    }
```

## Request correlation

ASGI middleware wraps the HTTP stack, including error responses. It accepts a single
`X-Request-ID` matching `[A-Za-z0-9._:-]{1,64}` or generates a UUIDv4. The response
echoes this ID. A context variable supplies `request_id` during the request and resets
on exit. Outside requests JSON logs use `null`. Access logs include the method, route
template and status, omitting raw URLs, request headers and bodies.

## Request flow: ingest

1. `POST /in/{slug}` — look up an **active** source by slug (404 otherwise).
2. Enforce the source's token-bucket rate limit (`429` with `Retry-After` if exceeded).
3. Read the body with a hard size cap (`413` if exceeded).
4. Verify the signature using the source's provider → `signature_status`.
5. If the source is strict and status is `invalid`/`missing` → `401`, nothing stored.
6. Atomically store the event and enqueue `pending` deliveries for active destinations (when `signature_status` is `valid` or `not_checked`), then return `202 {id, signature_status}`.

Default is *store and flag* rather than reject, so you never lose a webhook because of a
misconfigured secret.

## Planned components

- **Local tunnel CLI** (TASK-008): stream events to `localhost` during development.
- See [roadmap.md](roadmap.md).

## Key decisions

Recorded as ADRs in [docs/adr/](adr/).

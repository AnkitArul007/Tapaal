---
name: write-tests
description: How to write unit and integration tests for Tapaal using pytest, the shared fixtures, and httpx. Use whenever behavior changes.
---

# Write tests

Read `tests/README.md` for fixtures. Examples: `tests/unit/test_signatures.py`,
`tests/integration/test_ingest_api.py`.

## Choose the level

| Testing… | Level | Location |
|---|---|---|
| Pure function (verifier, parser, backoff calculation) | unit | `tests/unit/` |
| Endpoint behavior, DB effects, auth | integration | `tests/integration/` |

## Patterns

```python
pytestmark = pytest.mark.integration


async def test_creates_thing(client: AsyncClient) -> None:  # authenticated
    response = await client.post("/api/v1/things", json={...})
    assert response.status_code == 201


async def test_requires_key(anon_client: AsyncClient) -> None:  # unauthenticated
    assert (await anon_client.get("/api/v1/things")).status_code == 401


async def test_with_existing_source(make_source: MakeSource, anon_client: AsyncClient) -> None:
    await make_source(slug="gh", signature_provider="github", signing_secret="secret123")
```

- Async tests need no decorator (`asyncio_mode = "auto"`).
- Use `@pytest.mark.parametrize` for input variations instead of copy-paste.
- Time-dependent code: inject a clock (see `StripeVerifier(clock=...)`) — don't sleep.
- Outgoing HTTP: inject an `httpx.AsyncClient(transport=httpx.MockTransport(handler))`. **No real network.**
- Settings overrides: `monkeypatch.setattr(get_settings(), "field", value)`.

## What to cover for each change

- The happy path
- Each validation/error branch (422, 401, 404, 409, 413…)
- Security properties (secret not in response, signature compare rejects tampering)
- Regression test for each bug fixed

## Rules

- Tests must be deterministic and independent (each gets a fresh DB).
- Name tests for behavior: `test_strict_source_rejects_bad_signatures`, not `test_ingest_3`.
- Coverage must stay ≥ 80% (`uv run pytest --cov`); aim higher for `signatures/` and `core/`.
- Postgres-only behavior (e.g. `SKIP LOCKED`): mark with `@pytest.mark.skipif(not TEST_DATABASE_URL, ...)`.

---
name: add-api-endpoint
description: How to add or modify a FastAPI endpoint following Tapaal's routes → services → models layering, with schemas, errors, auth and tests.
---

# Add an API endpoint

Reference implementation: `src/tapaal/api/routes/sources.py` + `services/sources.py` + `schemas/source.py`.

## Steps

1. **Schema** — in `src/tapaal/schemas/<resource>.py` define `<Thing>Create`, `<Thing>Update`
   (all fields optional), `<Thing>Read` (`model_config = ConfigDict(from_attributes=True)`).
   Validate with `Field(...)` constraints. Never put secrets in `Read` schemas.
2. **Service** — in `src/tapaal/services/<resource>.py` write `async def` functions taking
   `session: AsyncSession` first. Raise `NotFoundError` / `ConflictError` from `core/errors.py`.
   No FastAPI imports. Commit inside the service.
3. **Route** — in `src/tapaal/api/routes/<resource>.py`:
   ```python
   router = APIRouter(prefix="/things", tags=["things"])


   @router.get("/{thing_id}")
   async def get_thing(thing_id: uuid.UUID, session: SessionDep) -> ThingRead:
       return to_read(await service.get_thing(session, thing_id))
   ```
   - Always annotate the return type. Use `status_code=` for 201/202/204.
   - Lists: `limit: LimitQuery = 50, offset: OffsetQuery = 0` → return `Page[ThingRead]`.
4. **Register** — management endpoints: `api_v1.include_router(...)` in `api/router.py`
   (gets API-key auth automatically). Public endpoints: `root_router` — **requires justification
   and a maintainer from Security (Anshu) to review**.
5. **Tests** — `tests/integration/test_<resource>_api.py`: happy path, 422 validation, 401 without key,
   404 unknown id, 409 conflicts if applicable.
6. **Docs** — add the endpoint to the API table in `README.md`; CHANGELOG `[Unreleased]`.

## Checklist

- [ ] Return type annotated; correct status code
- [ ] Input validated by schema; secrets write-only
- [ ] Logic in service, not route
- [ ] Auth correct (under `/api/v1` unless deliberately public)
- [ ] Tests for success + every error path
- [ ] README + CHANGELOG updated

## Pitfalls

- Path ordering: define `/things/special` **before** `/things/{thing_id}`.
- Don't return ORM objects with lazy relationships — async lazy loading raises `MissingGreenlet`.
  Convert to schemas explicitly or use `selectinload`.

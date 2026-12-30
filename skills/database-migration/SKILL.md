---
name: database-migration
description: How to change SQLAlchemy models and create a correct, reviewed Alembic migration. Use whenever anything in src/tapaal/models changes.
---

# Database migration

## Steps

1. **Edit the model** in `src/tapaal/models/`. Typed style only:
   ```python
   delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
   ```
   - New model? Inherit `Base` (+ `TimestampMixin` if useful) and **import it in `models/__init__.py`**.
   - JSON → `JSONType`; IDs → `Uuid` with `default=uuid.uuid4`; FKs → `ondelete=` explicit + `index=True`.
2. **Start Postgres at the current head:**
   ```bash
   docker compose up -d db
   uv run alembic upgrade head
   ```
3. **Autogenerate:**
   ```bash
   uv run alembic revision --autogenerate -m "add deliveries table"
   ```
4. **Review the generated file by hand** in `migrations/versions/`. Autogenerate misses or gets wrong:
   - column/table **renames** (shows as drop + add → data loss! rewrite with `op.alter_column`/`op.rename_table`)
   - server defaults, enum changes, data backfills
   - adding a NOT NULL column to a table with rows → add nullable, backfill, then set NOT NULL
5. **Round-trip test:**
   ```bash
   uv run alembic upgrade head && uv run alembic downgrade -1 && uv run alembic upgrade head
   uv run alembic check        # must report "No new upgrade operations detected"
   ```
6. **Run the tests** (they use `create_all`, so they test models, not migrations — CI checks migrations separately).

## Rules

- One migration per logical change, in the same PR as the model change.
- **Never edit a migration that is already on `main`.** Write a new one.
- `downgrade()` must work (or raise with a clear message if truly irreversible — needs maintainer OK).
- Large tables: avoid locking operations; create indexes with `postgresql_concurrently=True` in a
  non-transactional migration when needed.
- Changes here need review from Siddharth (data owner).

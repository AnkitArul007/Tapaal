"""Add an event source and received time composite index.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-30
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_events_source_id_received_at",
        "events",
        ["source_id", sa.text("received_at DESC")],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_events_source_id_received_at", table_name="events")

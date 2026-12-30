"""Add per-source ingest_rps and ingest_burst columns to sources.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-30
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("sources", sa.Column("ingest_rps", sa.Float(), nullable=True))
    op.add_column("sources", sa.Column("ingest_burst", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("sources", "ingest_burst")
    op.drop_column("sources", "ingest_rps")

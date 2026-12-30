"""Widen sources.signing_secret to TEXT for encrypted ciphertexts.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-30

Notes on migration & backfill:
``EncryptedString`` prefixes Fernet ciphertexts with ``enc:v1:``. Existing unprefixed rows
continue to read transparently during upgrade and are encrypted automatically whenever
updated or rotated with ``rotate_ciphertext``.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "sources",
        "signing_secret",
        existing_type=sa.String(length=512),
        type_=sa.Text(),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "sources",
        "signing_secret",
        existing_type=sa.Text(),
        type_=sa.String(length=512),
        existing_nullable=True,
    )

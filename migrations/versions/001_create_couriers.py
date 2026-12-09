"""create couriers table

Revision ID: 001
Revises:
Create Date: 2026-12-09

Playbook section 6.2, migration 001 (owner: Qedir, R2).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "couriers",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        # Blank or whitespace-only values are rejected even if API validation is bypassed.
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_couriers_name_not_blank"),
        sa.CheckConstraint("length(trim(phone)) > 0", name="ck_couriers_phone_not_blank"),
    )


def downgrade() -> None:
    op.drop_table("couriers")

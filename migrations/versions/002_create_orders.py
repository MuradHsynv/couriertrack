"""create orders table

Revision ID: 002
Revises: 001
Create Date: 2026-12-09

Playbook section 6.2, migration 002 (owner: Qedir, R2).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: str | None = "001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ORDER_STATUSES = (
    "CREATED",
    "ASSIGNED",
    "PICKED_UP",
    "IN_TRANSIT",
    "DELIVERED",
    "FAILED",
    "CANCELLED",
)


def upgrade() -> None:
    status_list = ", ".join(f"'{status}'" for status in ORDER_STATUSES)
    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("reference", sa.Text(), nullable=False),
        sa.Column("recipient_name", sa.Text(), nullable=False),
        sa.Column("pickup_address", sa.Text(), nullable=False),
        sa.Column("dropoff_address", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="CREATED"),
        sa.Column("courier_id", sa.Uuid(), nullable=True),
        sa.Column("delivery_attempts", sa.Integer(), nullable=False, server_default="0"),
        # Optimistic-locking counter (BR-9): every update does version = version + 1.
        sa.Column("version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("reference", name="uq_orders_reference"),
        sa.ForeignKeyConstraint(["courier_id"], ["couriers.id"], name="fk_orders_courier_id"),
        # Named so a later migration (e.g. live drill: new RETURNED status) can drop it.
        sa.CheckConstraint(f"status IN ({status_list})", name="ck_orders_status"),
        sa.CheckConstraint("delivery_attempts >= 0", name="ck_orders_delivery_attempts"),
    )
    op.create_index("idx_orders_status", "orders", ["status"])
    op.create_index("idx_orders_courier_id", "orders", ["courier_id"])


def downgrade() -> None:
    op.drop_index("idx_orders_courier_id", table_name="orders")
    op.drop_index("idx_orders_status", table_name="orders")
    op.drop_table("orders")

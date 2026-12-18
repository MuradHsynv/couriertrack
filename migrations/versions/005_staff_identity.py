"""Internal accounts, revocable sessions and login throttling."""

import sqlalchemy as sa
from alembic import op

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "staff",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("login", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("courier_id", sa.Uuid(), sa.ForeignKey("couriers.id"), unique=True),
        sa.CheckConstraint("role IN ('admin','dispatcher','courier')"),
        sa.CheckConstraint("(role = 'courier') = (courier_id IS NOT NULL)"),
    )
    op.create_table(
        "staff_sessions",
        sa.Column("digest", sa.Text(), primary_key=True),
        sa.Column("staff_id", sa.Uuid(), sa.ForeignKey("staff.id"), nullable=False, index=True),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False, index=True),
    )
    op.create_table(
        "login_limits",
        sa.Column("bucket", sa.Integer(), primary_key=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("until", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("login_limits")
    op.drop_table("staff_sessions")
    op.drop_table("staff")

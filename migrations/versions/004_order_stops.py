"""Store verified pickup and drop-off coordinates separately from order status."""

import sqlalchemy as sa
from alembic import op

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "order_stops",
        sa.Column("order_id", sa.Uuid(), sa.ForeignKey("orders.id", ondelete="CASCADE")),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("order_id", "kind"),
        sa.CheckConstraint("kind IN ('pickup', 'dropoff')", name="ck_stop_kind"),
        sa.CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_stop_lat"),
        sa.CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_stop_lng"),
        sa.CheckConstraint("revision > 0", name="ck_stop_revision"),
    )


def downgrade() -> None:
    op.drop_table("order_stops")

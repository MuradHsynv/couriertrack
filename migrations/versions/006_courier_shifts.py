"""One active, consented foreground sharing session per courier."""

import sqlalchemy as sa
from alembic import op

revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "courier_shifts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "courier_id", sa.Uuid(), sa.ForeignKey("couriers.id"), unique=True, nullable=False
        ),
        sa.Column(
            "session_digest",
            sa.Text(),
            sa.ForeignKey("staff_sessions.digest", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sampled_at", sa.DateTime(timezone=True)),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("accuracy", sa.Float()),
        sa.CheckConstraint("latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180"),
    )


def downgrade() -> None:
    op.drop_table("courier_shifts")

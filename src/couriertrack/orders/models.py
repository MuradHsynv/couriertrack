"""SQLAlchemy model for the orders table (migration 002)."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Integer, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from couriertrack.shared.db import Base


class Order(Base):
    __tablename__ = "orders"
    # Fetch server-generated values (created_at, updated_at) right after INSERT via RETURNING.
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    reference: Mapped[str] = mapped_column(Text, unique=True)
    recipient_name: Mapped[str] = mapped_column(Text)
    pickup_address: Mapped[str] = mapped_column(Text)
    dropoff_address: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default="CREATED", server_default="CREATED")
    # The database enforces the foreign key to couriers (migration 002). The model
    # deliberately has no ForeignKey/relationship, so orders/ never imports couriers/.
    courier_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    delivery_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Optimistic-locking counter (BR-9): every update_if_version() bumps it by one.
    version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

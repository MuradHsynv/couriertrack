"""SQLAlchemy model for the couriers table (migration 001)."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Text, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column

from couriertrack.shared.db import Base


class Courier(Base):
    __tablename__ = "couriers"
    # Fetch server-generated values (created_at) right after INSERT via RETURNING.
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(Text)
    phone: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

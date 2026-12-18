"""Append-only status history model and repository. Implements HistoryPort.

Rule from playbook section 6.3: repositories share the request's Session and
only call flush(); the use case (orders.service or tracking.engine) owns commit().
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, Text, Uuid, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from couriertrack.shared.db import Base
from couriertrack.tracking.ports import HistoryEventDTO


class NotificationJob(Base):
    __tablename__ = "notification_jobs"
    event_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    state: Mapped[str] = mapped_column(default="queued")
    attempts: Mapped[int] = mapped_column(default=0)
    lease: Mapped[UUID | None]
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class StatusHistory(Base):
    __tablename__ = "status_history"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    from_status: Mapped[str | None] = mapped_column(Text, nullable=True)
    to_status: Mapped[str] = mapped_column(Text, nullable=False)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


def _to_dto(entry: StatusHistory) -> HistoryEventDTO:
    return HistoryEventDTO(
        id=entry.id,
        order_id=entry.order_id,
        from_status=entry.from_status,
        to_status=entry.to_status,
        actor=entry.actor,
        note=entry.note,
        created_at=entry.created_at,
    )


class HistoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def append(
        self,
        order_id: UUID,
        from_status: str | None,
        to_status: str,
        actor: str,
        note: str | None = None,
    ) -> None:
        entry = StatusHistory(
            order_id=order_id,
            from_status=from_status,
            to_status=to_status,
            actor=actor,
            note=note,
        )
        self._session.add(entry)
        self._session.flush()
        # Enqueue in the same transaction. External delivery runs after commit.
        self._session.add(NotificationJob(event_id=entry.id))
        self._session.flush()

    def list_by_order(self, order_id: UUID) -> list[HistoryEventDTO]:
        stmt = (
            select(StatusHistory)
            .where(StatusHistory.order_id == order_id)
            .order_by(StatusHistory.id.asc())
        )
        return [_to_dto(entry) for entry in self._session.scalars(stmt)]

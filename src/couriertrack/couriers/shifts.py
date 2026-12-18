"""Consented foreground tracking. Keep one point, never a route history."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from couriertrack.couriers.models import Courier
from couriertrack.shared.auth import COOKIE, current_staff
from couriertrack.shared.config import settings
from couriertrack.shared.db import Base, get_db
from couriertrack.shared.errors import AppError
from couriertrack.shared.identity import LoginSession, Staff, digest
from couriertrack.shared.remote import ROLE, call

router = APIRouter(tags=["location"])


class Shift(Base):
    __tablename__ = "courier_shifts"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    courier_id: Mapped[UUID]
    session_digest: Mapped[str]
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sampled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    accuracy: Mapped[float | None]


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: float = Field(ge=0, le=100000)
    sampled_at: AwareDatetime


class Snapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    courier_id: UUID
    started_at: datetime
    sampled_at: datetime | None
    latitude: float | None
    longitude: float | None
    accuracy: float | None


def my_session(request: Request, staff: Staff = Depends(current_staff)) -> str:
    if staff.role != "courier":
        raise AppError("FORBIDDEN", "Courier access required.", 403)
    return digest(request.cookies[COOKIE])


def expire_points(db: Session) -> None:
    now = datetime.now(UTC)
    if ROLE == "location":
        tokens = list(db.scalars(select(Shift.session_digest)))
        if tokens:
            live = call("identity", "/auth/internal/sessions", tokens)
            db.execute(delete(Shift).where(Shift.session_digest.in_(set(tokens) - set(live))))
    else:
        db.execute(delete(LoginSession).where(LoginSession.expires <= now))
    cutoff = now - timedelta(seconds=settings.LOCATION_RETENTION_SECONDS)
    db.execute(
        update(Shift)
        .where(Shift.sampled_at < cutoff)
        .values(latitude=None, longitude=None, accuracy=None, sampled_at=None)
    )


@router.get("/shifts/me")
def my_shift(token: str = Depends(my_session), db: Session = Depends(get_db)) -> Snapshot | None:
    expire_points(db)
    shift = db.scalar(select(Shift).where(Shift.session_digest == token))
    result = Snapshot.model_validate(shift) if shift else None
    db.commit()
    return result


@router.post("/shifts", status_code=201)
def start(
    token: str = Depends(my_session),
    staff: Staff = Depends(current_staff),
    db: Session = Depends(get_db),
) -> Snapshot:
    expire_points(db)
    if ROLE == "location":
        enabled = bool(call("delivery", "/internal/v1/active", [str(staff.courier_id)]))
    else:
        courier = db.get(Courier, staff.courier_id, with_for_update=True)
        enabled = courier is not None and courier.is_active
    if not enabled:
        raise AppError("COURIER_INACTIVE", "You must be active to start a shift.", 409)
    shift = Shift(courier_id=staff.courier_id, session_digest=token, started_at=datetime.now(UTC))
    db.add(shift)
    try:
        db.flush()
        result = Snapshot.model_validate(shift)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            "SHIFT_ACTIVE", "End your existing shift before starting another.", 409
        ) from exc
    return result


@router.delete("/shifts/{shift_id}")
def stop(
    shift_id: UUID, token: str = Depends(my_session), db: Session = Depends(get_db)
) -> dict[str, bool]:
    db.execute(delete(Shift).where(Shift.id == shift_id, Shift.session_digest == token))
    db.commit()
    return {"ended": True}


@router.put("/shifts/{shift_id}/location")
def report(
    shift_id: UUID,
    sample: Sample,
    token: str = Depends(my_session),
    db: Session = Depends(get_db),
) -> Snapshot:
    query = select(Shift).where(Shift.id == shift_id, Shift.session_digest == token)
    if ROLE != "location":
        query = query.join(Courier, Shift.courier_id == Courier.id).where(
            Courier.is_active.is_(True)
        )
    row = db.scalar(query.with_for_update(of=Shift))
    if (
        ROLE == "location"
        and row
        and not call("delivery", "/internal/v1/active", [str(row.courier_id)])
    ):
        row = None
    if not row:
        raise AppError("SHIFT_CLOSED", "No active sharing session.", 404)
    now = datetime.now(UTC)
    if not now - timedelta(minutes=2) <= sample.sampled_at <= now + timedelta(seconds=15):
        raise AppError("STALE_SAMPLE", "Check your clock and send a current position.", 422)
    if sample.sampled_at < row.started_at - timedelta(seconds=15):
        raise AppError("STALE_SAMPLE", "Position predates this shift.", 422)
    if row.sampled_at is None or sample.sampled_at > row.sampled_at:
        row.latitude = sample.latitude
        row.longitude = sample.longitude
        row.accuracy = sample.accuracy
        row.sampled_at = sample.sampled_at
    result = Snapshot.model_validate(row)
    db.commit()
    return result


@router.get("/operations/locations")
def locations(
    staff: Staff = Depends(current_staff), db: Session = Depends(get_db)
) -> list[Snapshot]:
    if staff.role not in {"admin", "dispatcher"}:
        raise AppError("FORBIDDEN", "Dispatcher access required.", 403)
    expire_points(db)
    if ROLE == "location":
        current = list(db.scalars(select(Shift).order_by(Shift.started_at.desc())))
        active = set(call("delivery", "/internal/v1/active", [str(s.courier_id) for s in current]))
        visible = [Snapshot.model_validate(s) for s in current if str(s.courier_id) in active]
        db.commit()
        return visible
    rows = db.scalars(
        select(Shift)
        .join(Courier, Shift.courier_id == Courier.id)
        .where(Courier.is_active.is_(True))
        .order_by(Shift.started_at.desc())
    )
    result = [Snapshot.model_validate(row) for row in rows]
    db.commit()
    return result

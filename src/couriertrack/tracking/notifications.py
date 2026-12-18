"""Private delivery inbox and version-one worker contract."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, Query
from pydantic import BaseModel
from sqlalchemy import BigInteger, and_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from couriertrack.shared.auth import current_staff
from couriertrack.shared.config import settings
from couriertrack.shared.db import Base, get_db
from couriertrack.shared.errors import AppError
from couriertrack.shared.identity import Staff
from couriertrack.shared.remote import ROLE, call, internal
from couriertrack.tracking.history import NotificationJob, StatusHistory

router = APIRouter(tags=["notifications"])
inbox_router = APIRouter(tags=["inbox"])
MAX_TRIES = 5


class Seen(Base):
    __tablename__ = "notification_reads"
    staff_id: Mapped[UUID] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)


class Notice(BaseModel):
    event_id: int
    order_id: UUID
    status: str
    at: datetime
    state: str
    read: bool


class Claim(BaseModel):
    event_id: int
    status: str
    at: datetime
    lease: UUID


class Receipt(BaseModel):
    lease: UUID
    sent: bool


def staff_only(account: Staff = Depends(current_staff)) -> Staff:
    if account.role not in {"admin", "dispatcher"}:
        raise AppError("FORBIDDEN", "Dispatcher access required.", 403)
    return account


def worker(authorization: str = Header("")) -> None:
    expected = settings.NOTIFICATION_WORKER_TOKEN.get_secret_value()
    if len(expected) < 32 or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + expected).encode()
    ):
        raise AppError("FORBIDDEN", "Worker access required.", 403)


@router.get("/internal/v1/events", dependencies=[Depends(internal)])
def events(before: int | None = None, db: Session = Depends(get_db)) -> list[Notice]:
    query = select(StatusHistory, NotificationJob.state).join(
        NotificationJob, NotificationJob.event_id == StatusHistory.id
    )
    if before is not None:
        query = query.where(StatusHistory.id < before)
    return [
        Notice(
            event_id=e.id,
            order_id=e.order_id,
            status=e.to_status,
            at=e.created_at,
            state=state,
            read=False,
        )
        for e, state in db.execute(query.order_by(StatusHistory.id.desc()).limit(100))
    ]


@inbox_router.get("/notifications")
def inbox(
    offset: int = Query(0, ge=0),
    unread: bool = False,
    account: Staff = Depends(staff_only),
    db: Session = Depends(get_db),
) -> list[Notice]:
    if ROLE == "notifications":
        page: list[Notice] = []
        path = "/internal/v1/events"
        while len(page) < 25:
            batch = [Notice.model_validate(row) for row in call("delivery", path)]
            if not batch:
                break
            seen = set(
                db.scalars(
                    select(Seen.event_id).where(
                        Seen.staff_id == account.id, Seen.event_id.in_([n.event_id for n in batch])
                    )
                )
            )
            for item in batch:
                item.read = item.event_id in seen
                if unread and item.read:
                    continue
                if offset:
                    offset -= 1
                else:
                    page.append(item)
                    if len(page) == 25:
                        break
            if len(batch) < 100:
                break
            path = f"/internal/v1/events?before={batch[-1].event_id}"
        return page
    query = (
        select(StatusHistory, NotificationJob.state, Seen.staff_id)
        .join(NotificationJob, NotificationJob.event_id == StatusHistory.id)
        .outerjoin(Seen, and_(Seen.event_id == StatusHistory.id, Seen.staff_id == account.id))
        .order_by(StatusHistory.id.desc())
        .limit(25)
        .offset(offset)
    )
    if unread:
        query = query.where(Seen.staff_id.is_(None))
    return [
        Notice(
            event_id=event.id,
            order_id=event.order_id,
            status=event.to_status,
            at=event.created_at,
            state=state,
            read=seen is not None,
        )
        for event, state, seen in db.execute(query)
    ]


@inbox_router.post("/notifications/{event_id}/read")
def mark_read(
    event_id: int, account: Staff = Depends(staff_only), db: Session = Depends(get_db)
) -> dict[str, bool]:
    if ROLE == "notifications":
        batch = call("delivery", f"/internal/v1/events?before={event_id + 1}")
        exists = bool(batch and batch[0]["event_id"] == event_id)
    else:
        exists = db.get(NotificationJob, event_id) is not None
    if not exists:
        raise AppError("NOT_FOUND", "Notification not found.", 404)
    db.execute(insert(Seen).values(event_id=event_id, staff_id=account.id).on_conflict_do_nothing())
    db.commit()
    return {"read": True}


@router.post("/internal/v1/notifications/claim", dependencies=[Depends(worker)])
def claim(db: Session = Depends(get_db)) -> Claim | None:
    now = datetime.now(UTC)
    # A lost final receipt must not leave a job permanently in progress.
    query = (
        select(NotificationJob)
        .where(
            NotificationJob.state.in_(["queued", "sending"]),
            NotificationJob.available_at <= now,
        )
        .order_by(NotificationJob.available_at, NotificationJob.event_id)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    job = db.scalar(query)
    if not job:
        return None
    if job.attempts >= MAX_TRIES:
        job.state = "dead"
        job.lease = None
        db.commit()
        return None
    event = db.get(StatusHistory, job.event_id)
    job.attempts += 1
    job.state = "sending"
    job.available_at = now + timedelta(seconds=90)
    job.lease = uuid4()
    message = Claim(event_id=event.id, status=event.to_status, at=event.created_at, lease=job.lease)
    db.commit()
    return message


@router.post("/internal/v1/notifications/{event_id}/receipt", dependencies=[Depends(worker)])
def receipt(event_id: int, body: Receipt, db: Session = Depends(get_db)) -> dict[str, str]:
    job = db.get(NotificationJob, event_id, with_for_update=True)
    if not job or job.lease != body.lease:
        raise AppError("STALE_LEASE", "Unknown or superseded lease.", 409)
    if job.state == "sending":
        if body.sent:
            job.state = "sent"
        else:
            job.state = "dead" if job.attempts >= MAX_TRIES else "queued"
            job.available_at = datetime.now(UTC) + timedelta(seconds=2**job.attempts)
        db.commit()
    return {"state": job.state}

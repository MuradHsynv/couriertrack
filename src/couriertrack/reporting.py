"""Persist a bounded daily series of aggregate observations without recipient data."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from couriertrack.shared.auth import require_dispatcher
from couriertrack.shared.db import get_db
from couriertrack.shared.remote import call

router = APIRouter(prefix="/reports", dependencies=[Depends(require_dispatcher)])


@router.get("/orders")
def report(db: Session = Depends(get_db)):
    totals = call("delivery", "/internal/v1/totals")
    now = datetime.now(UTC)
    day = now.astimezone(ZoneInfo("Asia/Baku")).date()
    data = {"day": day, "observed": now, **totals}
    db.execute(
        text("""
        INSERT INTO reports(day, observed, total, delivered, failed, cancelled)
        VALUES (:day,:observed,:total,:delivered,:failed,:cancelled)
        ON CONFLICT (day) DO UPDATE SET observed=excluded.observed, total=excluded.total,
        delivered=excluded.delivered, failed=excluded.failed, cancelled=excluded.cancelled
        WHERE reports.observed < excluded.observed
    """),
        data,
    )
    db.commit()
    return data


@router.get("/history")
def history(db: Session = Depends(get_db)):
    return [
        dict(r)
        for r in db.execute(text("SELECT * FROM reports ORDER BY day DESC LIMIT 30")).mappings()
    ]

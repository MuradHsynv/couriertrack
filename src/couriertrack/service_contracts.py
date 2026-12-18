from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from couriertrack.couriers.models import Courier
from couriertrack.orders.models import Order
from couriertrack.shared.db import get_db
from couriertrack.shared.remote import internal

router = APIRouter(prefix="/internal/v1", dependencies=[Depends(internal)])


@router.get("/totals")
def totals(db: Session = Depends(get_db)):
    counts = dict(db.execute(select(Order.status, func.count()).group_by(Order.status)).all())
    return {
        "total": sum(counts.values()),
        "delivered": counts.get("DELIVERED", 0),
        "failed": counts.get("FAILED", 0),
        "cancelled": counts.get("CANCELLED", 0),
    }


@router.post("/active")
def active(ids: list[UUID], db: Session = Depends(get_db)) -> list[UUID]:
    return list(db.scalars(select(Courier.id).where(Courier.id.in_(ids), Courier.is_active)))

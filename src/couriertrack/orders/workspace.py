"""Read-only dispatcher projections. No changes to the status engine or public API."""

from datetime import date, datetime, time, timedelta
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from couriertrack.orders.models import Order
from couriertrack.orders.schemas import OrderOut, OrderStatusName
from couriertrack.shared.config import settings
from couriertrack.shared.db import get_db
from couriertrack.shared.errors import DomainValidationError

router = APIRouter(tags=["orders"])


class OrderPage(BaseModel):
    items: list[OrderOut]
    total: int
    status_counts: dict[str, int]
    max_attempts: int
    max_active_orders: int


@router.get("/operations/orders")
def workspace_orders(
    q: str = Query("", max_length=120),
    status: OrderStatusName | None = None,
    courier_id: UUID | None = None,
    start: date | None = None,
    end: date | None = None,
    sort: Literal["newest", "oldest", "recipient"] = "newest",
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> OrderPage:
    """Return one page plus counts before applying the status tab. Dates use Baku time."""
    if start and end and start > end:
        raise DomainValidationError("Start date cannot be after end date.")
    filters = []
    if term := q.strip():
        filters.append(
            or_(
                Order.reference.icontains(term, autoescape=True),
                Order.recipient_name.icontains(term, autoescape=True),
            )
        )
    if courier_id:
        filters.append(Order.courier_id == courier_id)
    zone = ZoneInfo("Asia/Baku")
    if start:
        filters.append(Order.created_at >= datetime.combine(start, time.min, zone))
    if end and end != date.max:
        midnight = datetime.combine(end + timedelta(days=1), time.min, zone)
        filters.append(Order.created_at < midnight)

    counts = dict(
        db.execute(select(Order.status, func.count()).where(*filters).group_by(Order.status)).all()
    )
    total = sum(counts.values()) if status is None else counts.get(status, 0)
    if status:
        filters.append(Order.status == status)
    ordering = {
        "newest": Order.created_at.desc(),
        "oldest": Order.created_at.asc(),
        "recipient": func.lower(Order.recipient_name),
    }
    rows = db.scalars(
        select(Order).where(*filters).order_by(ordering[sort], Order.id).offset(offset).limit(limit)
    )
    return OrderPage(
        items=[OrderOut.model_validate(row) for row in rows],
        total=total,
        status_counts=counts,
        max_attempts=settings.MAX_ATTEMPTS,
        max_active_orders=settings.MAX_ACTIVE_ORDERS,
    )

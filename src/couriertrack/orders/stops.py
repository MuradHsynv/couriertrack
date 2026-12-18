"""Private dispatcher map data. Geographical corrections never change order status."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, String, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from couriertrack.orders.models import Order
from couriertrack.orders.schemas import OrderStatusName
from couriertrack.shared.db import Base, get_db
from couriertrack.shared.errors import AppError, OrderNotFound

router = APIRouter(tags=["dispatch"])
Kind = Literal["pickup", "dropoff"]


class Stop(Base):
    __tablename__ = "order_stops"

    order_id: Mapped[UUID] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(8), primary_key=True)
    latitude: Mapped[float]
    longitude: Mapped[float]
    revision: Mapped[int]
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Coordinates(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, from_attributes=True)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class CorrectStop(Coordinates):
    expected_revision: int = Field(ge=0)


class StopOut(Coordinates):
    kind: Kind
    revision: int
    updated_at: datetime


@router.get("/operations/stops")
def list_stops(
    order_id: list[UUID] = Query(min_length=1, max_length=100),
    db: Session = Depends(get_db),
) -> dict[UUID, list[StopOut]]:
    """Load pins for one page in a single query. Missing keys mean no known pins."""
    result: dict[UUID, list[StopOut]] = {}
    for pin in db.scalars(select(Stop).where(Stop.order_id.in_(order_id)).order_by(Stop.kind)):
        result.setdefault(pin.order_id, []).append(StopOut.model_validate(pin))
    return result


@router.put("/orders/{order_id}/stops/{kind}")
def place_stop(
    order_id: UUID, kind: Kind, body: CorrectStop, db: Session = Depends(get_db)
) -> StopOut:
    # Serialize initial placement as well as concurrent corrections. Maintain a
    # separate revision per stop so optimistically locked status writes stay intact.
    status: OrderStatusName | None = db.scalar(
        select(Order.status).where(Order.id == order_id).with_for_update()
    )
    if status is None:
        raise OrderNotFound(str(order_id))
    if status in {"DELIVERED", "CANCELLED"}:
        raise AppError("ORDER_CLOSED", "Closed delivery locations cannot be edited.", 409)
    pin = db.get(Stop, (order_id, kind))
    if (pin.revision if pin else 0) != body.expected_revision:
        raise AppError("STOP_CONFLICT", "This pin changed. Refresh before saving.", 409)
    if pin is None:
        pin = Stop(order_id=order_id, kind=kind)
        db.add(pin)
    pin.latitude = body.latitude
    pin.longitude = body.longitude
    pin.revision = body.expected_revision + 1
    db.flush()
    result = StopOut.model_validate(pin)
    db.commit()
    return result

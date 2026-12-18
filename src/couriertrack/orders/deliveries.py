"""Courier self-service. Staff identities are bound to a single courier server-side."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from couriertrack.orders.models import Order
from couriertrack.orders.ports import OrdersPort
from couriertrack.orders.schemas import OrderOut
from couriertrack.shared.auth import current_staff
from couriertrack.shared.config import ACTIVE_ORDER_STATUSES, settings
from couriertrack.shared.db import get_db
from couriertrack.shared.dependencies import get_actor, get_orders_port, get_status_engine
from couriertrack.shared.errors import AppError, OrderNotFound
from couriertrack.shared.identity import Staff
from couriertrack.tracking.ports import StatusEnginePort

router = APIRouter(prefix="/my-deliveries", tags=["courier"])


def courier_identity(staff: Staff = Depends(current_staff)) -> UUID:
    if staff.role != "courier" or staff.courier_id is None:
        raise AppError("FORBIDDEN", "Courier login required.", 403)
    return staff.courier_id


class CourierAction(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    to_status: Literal["PICKED_UP", "IN_TRANSIT", "FAILED", "DELIVERED"]
    expected_version: int = Field(ge=0)
    note: str | None = Field(None, max_length=500)


class DeliveryList(BaseModel):
    items: list[OrderOut]
    max_attempts: int


@router.get("")
def assigned_deliveries(
    completed: bool = False,
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    courier: UUID = Depends(courier_identity),
    db: Session = Depends(get_db),
) -> DeliveryList:
    statuses = {"DELIVERED"} if completed else ACTIVE_ORDER_STATUSES
    rows = db.scalars(
        select(Order)
        .where(Order.courier_id == courier, Order.status.in_(statuses))
        .order_by(Order.updated_at.desc(), Order.id)
        .offset(offset)
        .limit(limit)
    )
    return DeliveryList(
        items=[OrderOut.model_validate(row) for row in rows], max_attempts=settings.MAX_ATTEMPTS
    )


@router.post("/{order_id}/status")
def courier_action(
    order_id: UUID,
    body: CourierAction,
    courier: UUID = Depends(courier_identity),
    actor: str = Depends(get_actor),
    orders: OrdersPort = Depends(get_orders_port),
    engine: StatusEnginePort = Depends(get_status_engine),
) -> OrderOut:
    order = orders.get(order_id)
    if order is None or order.courier_id != courier:
        raise OrderNotFound(str(order_id))
    # The engine checks the version from this ownership snapshot again on write.
    # Never accept a future client version that might match a later reassignment.
    if order.version != body.expected_version:
        raise AppError("VERSION_CONFLICT", "Delivery changed. Refresh and retry.", 409)
    if body.to_status == "FAILED" and not body.note:
        raise AppError("REASON_REQUIRED", "Describe the failed attempt.", 422)
    updated = engine.change_status(
        order_id=order_id,
        to_status=body.to_status,
        actor=actor,
        expected_version=order.version,
        note=body.note,
    )
    return OrderOut.model_validate(updated)

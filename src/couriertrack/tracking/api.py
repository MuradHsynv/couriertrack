"""HTTP endpoints for order assignment, status transitions, and history.

Playbook sections 6.4 and 9.3 (owner: Royal, R3).
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from couriertrack.orders.ports import OrdersPort
from couriertrack.shared.dependencies import (
    get_actor,
    get_history_port,
    get_orders_port,
    get_status_engine,
)
from couriertrack.shared.errors import OrderNotFound
from couriertrack.tracking.ports import HistoryPort, StatusEnginePort
from couriertrack.tracking.transitions import OrderStatus

router = APIRouter(tags=["tracking"])


class AssignOrderRequest(BaseModel):
    courier_id: UUID
    note: str | None = None
    expected_version: int | None = None


class ChangeStatusRequest(BaseModel):
    to_status: str
    note: str | None = None
    expected_version: int | None = None
    courier_id: UUID | None = None


class OrderStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reference: str
    recipient_name: str
    pickup_address: str
    dropoff_address: str
    status: str
    courier_id: UUID | None
    delivery_attempts: int
    version: int
    created_at: datetime
    updated_at: datetime


class HistoryEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: UUID
    from_status: str | None
    to_status: str
    actor: str
    note: str | None
    created_at: datetime


@router.post("/orders/{order_id}/assign", response_model=OrderStatusOut)
def assign_order(
    order_id: UUID,
    body: AssignOrderRequest,
    actor: str = Depends(get_actor),
    engine: StatusEnginePort = Depends(get_status_engine),
) -> OrderStatusOut:
    updated = engine.change_status(
        order_id=order_id,
        to_status=OrderStatus.ASSIGNED.value,
        actor=actor,
        note=body.note,
        expected_version=body.expected_version,
        courier_id=body.courier_id,
    )
    return OrderStatusOut.model_validate(updated)


@router.post("/orders/{order_id}/status", response_model=OrderStatusOut)
def change_order_status(
    order_id: UUID,
    body: ChangeStatusRequest,
    actor: str = Depends(get_actor),
    engine: StatusEnginePort = Depends(get_status_engine),
) -> OrderStatusOut:
    updated = engine.change_status(
        order_id=order_id,
        to_status=body.to_status,
        actor=actor,
        note=body.note,
        expected_version=body.expected_version,
        courier_id=body.courier_id,
    )
    return OrderStatusOut.model_validate(updated)


@router.get("/orders/{order_id}/history", response_model=list[HistoryEventOut])
def get_order_history(
    order_id: UUID,
    orders_port: OrdersPort = Depends(get_orders_port),
    history_port: HistoryPort = Depends(get_history_port),
) -> list[HistoryEventOut]:
    order = orders_port.get(order_id)
    if order is None:
        raise OrderNotFound(str(order_id))
    events = history_port.list_by_order(order_id)
    return [HistoryEventOut.model_validate(event) for event in events]

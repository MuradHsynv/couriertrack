from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from couriertrack.orders.ports import OrdersPort
from couriertrack.shared.dependencies import get_history_port, get_orders_port
from couriertrack.shared.errors import AppError
from couriertrack.tracking.ports import HistoryPort

router = APIRouter(tags=["public-tracking"])


class PublicEventOut(BaseModel):
    from_status: str | None
    to_status: str
    at: datetime


class PublicTrackingOut(BaseModel):
    reference: str
    status: str
    events: list[PublicEventOut]


@router.get("/track/{reference}", response_model=PublicTrackingOut)
def track_order_public(
    reference: str,
    orders_port: OrdersPort = Depends(get_orders_port),
    history_port: HistoryPort = Depends(get_history_port),
) -> PublicTrackingOut:
    reference = reference.strip()
    order = orders_port.get_by_reference(reference)
    if order is None:
        raise AppError("ORDER_NOT_FOUND", "No parcel found for this tracking code.", 404)

    return PublicTrackingOut(
        reference=order.reference,
        status=order.status,
        events=[
            PublicEventOut(
                from_status=event.from_status,
                to_status=event.to_status,
                at=event.created_at,
            )
            for event in history_port.list_by_order(order.id)
        ],
    )

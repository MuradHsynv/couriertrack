"""HTTP endpoints for orders (playbook section 6.4, R2-S5).

Status changes are NOT here: they go through tracking/api.py and the status engine.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from couriertrack.orders.repository import OrdersRepository
from couriertrack.orders.schemas import OrderCreate, OrderOut, OrderStatusName
from couriertrack.orders.service import OrderService
from couriertrack.orders.workspace import router as workspace_router
from couriertrack.shared.db import get_db
from couriertrack.shared.dependencies import get_actor, get_history_port
from couriertrack.tracking.ports import HistoryPort

router = APIRouter(tags=["orders"])
router.include_router(workspace_router)


def get_order_service(
    db: Session = Depends(get_db), history: HistoryPort = Depends(get_history_port)
) -> OrderService:
    return OrderService(db, OrdersRepository(db), history)


@router.post("/orders", status_code=201, response_model=OrderOut)
def create_order(
    body: OrderCreate,
    actor: str = Depends(get_actor),
    service: OrderService = Depends(get_order_service),
) -> OrderOut:
    order = service.create_order(
        recipient_name=body.recipient_name,
        pickup_address=body.pickup_address,
        dropoff_address=body.dropoff_address,
        actor=actor,
    )
    return OrderOut.model_validate(order)


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: UUID, service: OrderService = Depends(get_order_service)) -> OrderOut:
    return OrderOut.model_validate(service.get_order(order_id))


@router.get("/orders", response_model=list[OrderOut])
def list_orders(
    status: OrderStatusName | None = None,
    courier_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: OrderService = Depends(get_order_service),
) -> list[OrderOut]:
    orders = service.list_orders(status=status, courier_id=courier_id, limit=limit, offset=offset)
    return [OrderOut.model_validate(o) for o in orders]

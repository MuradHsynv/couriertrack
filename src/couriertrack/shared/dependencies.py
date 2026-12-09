from fastapi import Depends, Request
from sqlalchemy.orm import Session

from couriertrack.couriers.ports import ActiveOrderCounter, CouriersPort
from couriertrack.orders.ports import OrdersPort
from couriertrack.shared.db import get_db
from couriertrack.tracking.ports import HistoryPort, StatusEnginePort


def get_actor(request: Request) -> str:
    state_actor = getattr(request.state, "actor", None)
    if state_actor:
        return str(state_actor)
    header_actor = (request.headers.get("X-Actor") or "").strip()
    return header_actor or "system"


def get_orders_port(db: Session = Depends(get_db)) -> OrdersPort:
    from couriertrack.orders.repository import OrdersRepository

    return OrdersRepository(db)


def get_active_order_counter(db: Session = Depends(get_db)) -> ActiveOrderCounter:
    from couriertrack.orders.repository import OrdersRepository

    return OrdersRepository(db)


def get_couriers_port(db: Session = Depends(get_db)) -> CouriersPort:
    from couriertrack.couriers.repository import CouriersRepository

    return CouriersRepository(db)


def get_history_port(db: Session = Depends(get_db)) -> HistoryPort:
    from couriertrack.tracking.history import HistoryRepository

    return HistoryRepository(db)


def get_status_engine(
    db: Session = Depends(get_db),
    orders_port: OrdersPort = Depends(get_orders_port),
    couriers_port: CouriersPort = Depends(get_couriers_port),
    active_counter: ActiveOrderCounter = Depends(get_active_order_counter),
    history_port: HistoryPort = Depends(get_history_port),
) -> StatusEnginePort:
    from couriertrack.tracking.engine import StatusEngine

    return StatusEngine(
        session=db,
        orders_port=orders_port,
        couriers_port=couriers_port,
        active_counter=active_counter,
        history_port=history_port,
    )

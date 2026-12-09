"""HTTP endpoints for couriers (playbook section 6.4, R2-S3)."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from couriertrack.couriers.ports import ActiveOrderCounter
from couriertrack.couriers.repository import CouriersRepository
from couriertrack.couriers.schemas import CourierCreate, CourierOut, CourierUpdateActive
from couriertrack.couriers.service import CourierService
from couriertrack.shared.db import get_db
from couriertrack.shared.dependencies import get_active_order_counter

router = APIRouter(tags=["couriers"])


def get_courier_service(db: Session = Depends(get_db)) -> CourierService:
    return CourierService(db, CouriersRepository(db))


@router.post("/couriers", status_code=201, response_model=CourierOut)
def create_courier(
    body: CourierCreate, service: CourierService = Depends(get_courier_service)
) -> CourierOut:
    return CourierOut.model_validate(service.create_courier(name=body.name, phone=body.phone))


@router.get("/couriers", response_model=list[CourierOut])
def list_couriers(
    is_active: bool | None = None, service: CourierService = Depends(get_courier_service)
) -> list[CourierOut]:
    return [CourierOut.model_validate(c) for c in service.list_couriers(is_active=is_active)]


@router.patch("/couriers/{courier_id}", response_model=CourierOut)
def set_courier_active(
    courier_id: UUID,
    body: CourierUpdateActive,
    service: CourierService = Depends(get_courier_service),
    # Only this endpoint needs the counter, so POST/GET keep working before
    # orders/repository.py (which implements it) lands on Day 3.
    active_counter: ActiveOrderCounter = Depends(get_active_order_counter),
) -> CourierOut:
    courier = service.set_active(courier_id, body.is_active, active_counter)
    return CourierOut.model_validate(courier)

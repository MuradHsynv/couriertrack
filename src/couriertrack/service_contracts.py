from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from couriertrack.couriers.models import Courier
from couriertrack.shared.db import get_db
from couriertrack.shared.remote import internal

router = APIRouter(prefix="/internal/v1", dependencies=[Depends(internal)])


@router.post("/active")
def active(ids: list[UUID], db: Session = Depends(get_db)) -> list[UUID]:
    return list(db.scalars(select(Courier.id).where(Courier.id.in_(ids), Courier.is_active)))

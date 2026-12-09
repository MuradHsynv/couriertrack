"""Data access for couriers. Implements CouriersPort.

Rule from playbook section 6.3: repositories share the request's Session and
only call flush(); the use case (service or status engine) owns commit().
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from couriertrack.couriers.models import Courier
from couriertrack.couriers.ports import CourierDTO


def _to_dto(courier: Courier) -> CourierDTO:
    return CourierDTO(
        id=courier.id,
        name=courier.name,
        phone=courier.phone,
        is_active=courier.is_active,
        created_at=courier.created_at,
    )


class CouriersRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, name: str, phone: str) -> CourierDTO:
        courier = Courier(name=name, phone=phone, is_active=True)
        self._session.add(courier)
        self._session.flush()
        return _to_dto(courier)

    def get(self, courier_id: UUID) -> CourierDTO | None:
        courier = self._session.get(Courier, courier_id)
        return _to_dto(courier) if courier else None

    def get_for_update(self, courier_id: UUID) -> CourierDTO | None:
        """SELECT ... FOR UPDATE: lock the courier row until the transaction ends (BR-5).

        A second transaction asking for the same lock waits until this one
        commits or rolls back, so capacity checks on one courier run one at a
        time. populate_existing re-reads the row even if this Session had it
        cached, so the caller always sees the latest committed values.
        """
        stmt = (
            select(Courier)
            .where(Courier.id == courier_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        courier = self._session.scalars(stmt).one_or_none()
        return _to_dto(courier) if courier else None

    def list_couriers(self, is_active: bool | None = None) -> list[CourierDTO]:
        stmt = select(Courier).order_by(Courier.created_at, Courier.id)
        if is_active is not None:
            stmt = stmt.where(Courier.is_active.is_(is_active))
        return [_to_dto(c) for c in self._session.scalars(stmt)]

    def update_active(self, courier_id: UUID, is_active: bool) -> CourierDTO | None:
        courier = self._session.get(Courier, courier_id)
        if courier is None:
            return None
        courier.is_active = is_active
        self._session.flush()
        return _to_dto(courier)

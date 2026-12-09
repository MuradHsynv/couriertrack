"""Courier use cases (R2-S3). This is the transaction boundary: it commits once.

Rule from playbook section 6.3: repositories only flush(); the service calls
session.commit() when all writes succeed, and rolls back on a domain error.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from couriertrack.couriers.ports import ActiveOrderCounter, CourierDTO
from couriertrack.couriers.repository import CouriersRepository
from couriertrack.shared.errors import AppError, CourierHasActiveOrders, CourierNotFound


class CourierService:
    def __init__(self, session: Session, repository: CouriersRepository) -> None:
        self._session = session
        self._repository = repository

    def create_courier(self, name: str, phone: str) -> CourierDTO:
        courier = self._repository.add(name=name, phone=phone)
        self._session.commit()
        return courier

    def list_couriers(self, is_active: bool | None = None) -> list[CourierDTO]:
        return self._repository.list_couriers(is_active=is_active)

    def set_active(
        self, courier_id: UUID, is_active: bool, active_counter: ActiveOrderCounter
    ) -> CourierDTO:
        """Activate or deactivate a courier; deactivation is blocked by active orders (BR-6).

        The courier row is locked first (SELECT ... FOR UPDATE), so an assignment
        cannot slip in between counting the active orders and saving the change.
        On rejection the transaction is rolled back at once to release that lock.
        """
        try:
            courier = self._repository.get_for_update(courier_id)
            if courier is None:
                raise CourierNotFound(str(courier_id))
            if not is_active:
                active_orders = active_counter.count_active_orders(courier_id)
                if active_orders > 0:
                    raise CourierHasActiveOrders(str(courier_id), active_orders)
            updated = self._repository.update_active(courier_id, is_active)
            self._session.commit()
        except AppError:
            self._session.rollback()
            raise
        return updated

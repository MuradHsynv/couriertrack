"""Order lifecycle states and allowed transition matrix (BR-1 through BR-4).

Playbook sections 3.1, 3.2, and 9.3 (owner: Royal, R3).
"""

from enum import StrEnum

from couriertrack.shared.config import ACTIVE_ORDER_STATUSES, settings


class OrderStatus(StrEnum):
    CREATED = "CREATED"
    ASSIGNED = "ASSIGNED"
    PICKED_UP = "PICKED_UP"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


TERMINAL_STATUSES: frozenset[OrderStatus] = frozenset(
    {OrderStatus.DELIVERED, OrderStatus.CANCELLED}
)

ALLOWED: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.CREATED: frozenset({OrderStatus.ASSIGNED, OrderStatus.CANCELLED}),
    OrderStatus.ASSIGNED: frozenset(
        {OrderStatus.CREATED, OrderStatus.PICKED_UP, OrderStatus.CANCELLED}
    ),
    OrderStatus.PICKED_UP: frozenset({OrderStatus.IN_TRANSIT}),
    OrderStatus.IN_TRANSIT: frozenset({OrderStatus.DELIVERED, OrderStatus.FAILED}),
    OrderStatus.DELIVERED: frozenset(),
    OrderStatus.FAILED: frozenset({OrderStatus.IN_TRANSIT, OrderStatus.CANCELLED}),
    OrderStatus.CANCELLED: frozenset(),
}


def is_allowed(from_status: str, to_status: str) -> bool:
    """Return True if transitioning from from_status to to_status is legal."""
    try:
        src = OrderStatus(from_status)
        dst = OrderStatus(to_status)
    except ValueError:
        return False
    return dst in ALLOWED[src]


__all__ = [
    "ACTIVE_ORDER_STATUSES",
    "ALLOWED",
    "TERMINAL_STATUSES",
    "OrderStatus",
    "is_allowed",
    "settings",
]

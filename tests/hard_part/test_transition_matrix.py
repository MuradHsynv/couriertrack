"""Exhaustive 7x7 = 49 transition matrix tests (BR-1 through BR-4, BR-10, GS-01, GS-02)."""

from itertools import product

import pytest

from couriertrack.tracking.transitions import (
    ALLOWED,
    TERMINAL_STATUSES,
    OrderStatus,
    is_allowed,
)

ALL_STATUSES: tuple[OrderStatus, ...] = tuple(OrderStatus)

EXPECTED_ALLOWED_PAIRS: set[tuple[OrderStatus, OrderStatus]] = {
    (OrderStatus.CREATED, OrderStatus.ASSIGNED),
    (OrderStatus.CREATED, OrderStatus.CANCELLED),
    (OrderStatus.ASSIGNED, OrderStatus.CREATED),
    (OrderStatus.ASSIGNED, OrderStatus.PICKED_UP),
    (OrderStatus.ASSIGNED, OrderStatus.CANCELLED),
    (OrderStatus.PICKED_UP, OrderStatus.IN_TRANSIT),
    (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED),
    (OrderStatus.IN_TRANSIT, OrderStatus.FAILED),
    (OrderStatus.FAILED, OrderStatus.IN_TRANSIT),
    (OrderStatus.FAILED, OrderStatus.CANCELLED),
}

ALL_49_PAIRS: list[tuple[OrderStatus, OrderStatus]] = list(product(ALL_STATUSES, ALL_STATUSES))
ALLOWED_PAIRS: list[tuple[OrderStatus, OrderStatus]] = [
    pair for pair in ALL_49_PAIRS if pair in EXPECTED_ALLOWED_PAIRS
]
FORBIDDEN_PAIRS: list[tuple[OrderStatus, OrderStatus]] = [
    pair for pair in ALL_49_PAIRS if pair not in EXPECTED_ALLOWED_PAIRS
]


def test_matrix_has_exact_49_pairs_with_10_allowed_and_39_forbidden() -> None:
    assert len(ALL_STATUSES) == 7
    assert len(ALL_49_PAIRS) == 49
    assert len(ALLOWED_PAIRS) == 10
    assert len(FORBIDDEN_PAIRS) == 39
    assert set(ALLOWED.keys()) == set(ALL_STATUSES)
    assert TERMINAL_STATUSES == frozenset({OrderStatus.DELIVERED, OrderStatus.CANCELLED})


@pytest.mark.parametrize(("from_status", "to_status"), ALLOWED_PAIRS)
def test_allowed_transition_pairs_return_true(
    from_status: OrderStatus,
    to_status: OrderStatus,
) -> None:
    """GS-01 / BR-1: Every legal edge in the 7x7 matrix is permitted."""
    assert is_allowed(from_status.value, to_status.value) is True


@pytest.mark.parametrize(("from_status", "to_status"), FORBIDDEN_PAIRS)
def test_forbidden_transition_pairs_return_false(
    from_status: OrderStatus,
    to_status: OrderStatus,
) -> None:
    """GS-02 / BR-1..BR-4: Every illegal or self-loop edge in the 7x7 matrix is rejected."""
    assert is_allowed(from_status.value, to_status.value) is False


@pytest.mark.parametrize(
    ("from_status", "to_status"),
    [
        ("", "ASSIGNED"),
        ("CREATED", ""),
        ("   ", "CANCELLED"),
        ("created", "ASSIGNED"),
        ("CREATED", "assigned"),
        ("TELEPORTED", "DELIVERED"),
        ("CREATED", "TELEPORTED"),
    ],
)
def test_unknown_or_non_canonical_status_strings_return_false(
    from_status: str,
    to_status: str,
) -> None:
    """GS-15: Unknown, blank, or wrong-case statuses never raise and always return False."""
    assert is_allowed(from_status, to_status) is False

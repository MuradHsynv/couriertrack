"""Pure unit tests for the order state-machine transition rules (BR-1 to BR-4).

Playbook sections 3.2 and 9.3 (owner: Royal, R3).
"""

import pytest

from couriertrack.tracking.transitions import (
    ACTIVE_ORDER_STATUSES,
    ALLOWED,
    TERMINAL_STATUSES,
    OrderStatus,
    is_allowed,
)

EXPECTED_ALLOWED: set[tuple[str, str]] = {
    ("CREATED", "ASSIGNED"),
    ("CREATED", "CANCELLED"),
    ("ASSIGNED", "CREATED"),
    ("ASSIGNED", "PICKED_UP"),
    ("ASSIGNED", "CANCELLED"),
    ("PICKED_UP", "IN_TRANSIT"),
    ("IN_TRANSIT", "DELIVERED"),
    ("IN_TRANSIT", "FAILED"),
    ("FAILED", "IN_TRANSIT"),
    ("FAILED", "CANCELLED"),
}


def test_every_order_status_is_present_in_allowed_table() -> None:
    assert set(ALLOWED.keys()) == set(OrderStatus)


@pytest.mark.parametrize(("src", "dst"), sorted(EXPECTED_ALLOWED))
def test_all_10_valid_transitions_are_allowed(src: str, dst: str) -> None:
    assert is_allowed(src, dst) is True


def test_full_49_pair_matrix_matches_specification() -> None:
    all_pairs = [(src.value, dst.value) for src in OrderStatus for dst in OrderStatus]
    assert len(all_pairs) == 49

    allowed_pairs = {(src, dst) for src, dst in all_pairs if is_allowed(src, dst)}
    forbidden_pairs = {(src, dst) for src, dst in all_pairs if not is_allowed(src, dst)}

    assert allowed_pairs == EXPECTED_ALLOWED
    assert len(forbidden_pairs) == 39


@pytest.mark.parametrize("status", [s.value for s in OrderStatus])
def test_same_state_transitions_are_forbidden(status: str) -> None:
    assert is_allowed(status, status) is False


@pytest.mark.parametrize("terminal", [OrderStatus.DELIVERED, OrderStatus.CANCELLED])
def test_terminal_states_have_no_outgoing_transitions(terminal: OrderStatus) -> None:
    assert terminal in TERMINAL_STATUSES
    assert ALLOWED[terminal] == frozenset()
    for target in OrderStatus:
        assert is_allowed(terminal.value, target.value) is False


def test_delivered_cannot_return_to_in_transit() -> None:
    assert is_allowed("DELIVERED", "IN_TRANSIT") is False


@pytest.mark.parametrize(
    ("src", "dst"),
    [
        ("CREATED", "PICKED_UP"),
        ("CREATED", "IN_TRANSIT"),
        ("CREATED", "DELIVERED"),
        ("ASSIGNED", "IN_TRANSIT"),
        ("ASSIGNED", "DELIVERED"),
        ("PICKED_UP", "DELIVERED"),
        ("PICKED_UP", "CANCELLED"),
        ("IN_TRANSIT", "CANCELLED"),
        ("FAILED", "DELIVERED"),
        ("FAILED", "ASSIGNED"),
    ],
)
def test_illegal_jumps_and_late_cancellations_are_forbidden(src: str, dst: str) -> None:
    assert is_allowed(src, dst) is False


@pytest.mark.parametrize(
    ("src", "dst"),
    [
        ("UNKNOWN", "ASSIGNED"),
        ("CREATED", "UNKNOWN"),
        ("", "ASSIGNED"),
        ("CREATED", ""),
        ("created", "assigned"),
        ("IN_TRANSIT", "delivered"),
    ],
)
def test_invalid_or_unknown_status_strings_return_false(src: str, dst: str) -> None:
    assert is_allowed(src, dst) is False


def test_active_order_statuses_include_failed_and_exclude_terminals() -> None:
    assert ACTIVE_ORDER_STATUSES == frozenset({"ASSIGNED", "PICKED_UP", "IN_TRANSIT", "FAILED"})
    assert "CREATED" not in ACTIVE_ORDER_STATUSES
    assert "DELIVERED" not in ACTIVE_ORDER_STATUSES
    assert "CANCELLED" not in ACTIVE_ORDER_STATUSES

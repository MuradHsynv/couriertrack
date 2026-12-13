from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from couriertrack.main import create_app
from couriertrack.shared.db import get_db
from couriertrack.tracking.history import HistoryRepository


@pytest.fixture
def tracking_client(session):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app) as client:
        yield client


def test_tracking_returns_only_public_fields_in_history_order(
    tracking_client, session, insert_order, insert_courier
) -> None:
    reference = "CT-ABC234"
    order_id = insert_order(status="ASSIGNED", courier_id=insert_courier(), reference=reference)
    other_order_id = insert_order()
    history = HistoryRepository(session)
    history.append(order_id, None, "CREATED", "dispatcher:private")
    history.append(other_order_id, None, "CREATED", "dispatcher:other")
    history.append(order_id, "CREATED", "ASSIGNED", "dispatcher:private", "Call +994501112233")

    response = tracking_client.get(f"/track/%20{reference}%20")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"reference", "status", "events"}
    assert body["reference"] == reference
    assert body["status"] == "ASSIGNED"
    events = body["events"]
    assert [(event["from_status"], event["to_status"]) for event in events] == [
        (None, "CREATED"),
        ("CREATED", "ASSIGNED"),
    ]
    stored_events = history.list_by_order(order_id)
    for event, stored in zip(events, stored_events, strict=True):
        assert set(event) == {"from_status", "to_status", "at"}
        assert datetime.fromisoformat(event["at"]) == stored.created_at
    assert "+994501112233" not in response.text
    assert "dispatcher:private" not in response.text


def test_tracking_unknown_reference_returns_404_envelope(tracking_client) -> None:
    response = tracking_client.get("/track/CT-NOTFOUND")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"

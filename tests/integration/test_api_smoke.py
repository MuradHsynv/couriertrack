from fastapi.testclient import TestClient


def _create_order(client: TestClient) -> dict:
    response = client.post(
        "/orders",
        json={
            "recipient_name": "Test Recipient",
            "pickup_address": "Test Pickup Address",
            "dropoff_address": "Test Dropoff Address",
        },
    )
    assert response.status_code == 201
    return response.json()


def _assign_order(client: TestClient, order: dict) -> dict:
    courier = client.post("/couriers", json={"name": "Test Courier", "phone": "+994500000000"})
    assert courier.status_code == 201
    assigned = client.post(
        f"/orders/{order['id']}/assign",
        json={"courier_id": courier.json()["id"], "expected_version": order["version"]},
    )
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "ASSIGNED"
    return assigned.json()


def test_web_frontend_serves_html(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<title>CourierTrack</title>" in response.text


def test_create_courier_empty_name_returns_422(client: TestClient) -> None:
    response = client.post("/couriers", json={"name": "   ", "phone": "+994500000000"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_order_starts_as_created(client: TestClient) -> None:
    order = _create_order(client)

    assert order["status"] == "CREATED"
    assert order["reference"].startswith("CT-")


def test_full_happy_path_delivery(client: TestClient) -> None:
    order = _assign_order(client, _create_order(client))

    for status in ("PICKED_UP", "IN_TRANSIT", "DELIVERED"):
        response = client.post(
            f"/orders/{order['id']}/status",
            json={"to_status": status, "expected_version": order["version"]},
        )
        assert response.status_code == 200
        order = response.json()
        assert order["status"] == status


def test_public_tracking_hides_private_data(client: TestClient) -> None:
    order = _assign_order(client, _create_order(client))
    private_note = "Test gate code 8675309"
    pickup = client.post(
        f"/orders/{order['id']}/status",
        json={"to_status": "PICKED_UP", "expected_version": order["version"], "note": private_note},
        headers={"X-Actor": "test-dispatcher"},
    )
    assert pickup.status_code == 200

    response = client.get(f"/track/{order['reference']}")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"reference", "status", "events"}
    assert body["reference"] == order["reference"]
    assert body["status"] == "PICKED_UP"
    assert [event["to_status"] for event in body["events"]] == ["CREATED", "ASSIGNED", "PICKED_UP"]
    assert all(set(event) == {"from_status", "to_status", "at"} for event in body["events"])
    assert private_note not in response.text
    assert "test-dispatcher" not in response.text


def test_public_tracking_unknown_reference_returns_404(client: TestClient) -> None:
    response = client.get("/track/CT-NOTFOUND")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"

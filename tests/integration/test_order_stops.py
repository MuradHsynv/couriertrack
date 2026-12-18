from uuid import uuid4

import pytest

PIN = {"latitude": 40.4093, "longitude": 49.8671, "expected_revision": 0}


def test_correct_stop_conflict_and_public_privacy(client, insert_order):
    order = insert_order(reference="CT-MAP001")
    url = f"/orders/{order}/stops"
    assert client.get(f"/operations/stops?order_id={order}").json() == {}
    first = client.put(f"{url}/pickup", json=PIN)
    assert first.status_code == 200
    assert first.json()["revision"] == 1
    assert client.put(f"{url}/dropoff", json=PIN).status_code == 200
    stale = client.put(f"{url}/pickup", json=PIN)
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "STOP_CONFLICT"
    changed = client.put(f"{url}/pickup", json={**PIN, "latitude": 41, "expected_revision": 1})
    assert changed.json()["revision"] == 2
    rows = client.get("/operations/stops", params={"order_id": [order, uuid4()]}).json()
    assert list(rows) == [str(order)]
    assert {r["kind"]: r["latitude"] for r in rows[str(order)]} == {
        "pickup": 41,
        "dropoff": 40.4093,
    }
    assert client.get(f"/orders/{order}").json()["version"] == 0
    assert client.get(f"/orders/{order}/history").json() == []
    public = client.get("/track/CT-MAP001").json()
    assert set(public) == {"reference", "status", "events"}


@pytest.mark.parametrize(
    "invalid", [{"latitude": 91}, {"longitude": -181}, {"expected_revision": -1}]
)
def test_invalid_stop(client, insert_order, invalid):
    url = f"/orders/{insert_order()}/stops/pickup"
    assert client.put(url, json={**PIN, **invalid}).status_code == 422


def test_closed_missing_and_limit(client, insert_order):
    closed = insert_order(status="CANCELLED")
    assert client.put(f"/orders/{closed}/stops/dropoff", json=PIN).status_code == 409
    assert client.put(f"/orders/{uuid4()}/stops/dropoff", json=PIN).status_code == 404
    assert client.get("/operations/stops", params={"order_id": [closed] * 101}).status_code == 422

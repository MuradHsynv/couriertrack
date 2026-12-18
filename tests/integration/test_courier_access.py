from pydantic import SecretStr

from couriertrack.shared.auth import NewAccount, create_account
from couriertrack.shared.config import settings

HEADERS = {"X-CT-Request": "1", "X-Actor": "fake"}
PASSWORD = "only-for-disposable-tests"


def test_courier_ownership_and_lifecycle(
    client, session, insert_courier, insert_order, monkeypatch
):
    monkeypatch.setattr(settings, "REQUIRE_AUTH", True)
    courier = insert_courier()
    other = insert_courier()
    own = insert_order(status="ASSIGNED", courier_id=courier)
    foreign = insert_order(status="ASSIGNED", courier_id=other)
    create_account(
        session,
        NewAccount(
            login="driver1", role="courier", courier_id=courier, password=SecretStr(PASSWORD)
        ),
    )
    assert client.get("/my-deliveries").status_code == 401
    login = client.post(
        "/auth/login", headers=HEADERS, json={"login": "driver1", "password": PASSWORD}
    )
    assert login.status_code == 200
    rows = client.get(f"/my-deliveries?courier_id={other}").json()["items"]
    assert [row["id"] for row in rows] == [str(own)]
    assert client.get(f"/orders/{foreign}").status_code == 403

    def change(status, version, order_id=own, **values):
        return client.post(
            f"/my-deliveries/{order_id}/status",
            headers=HEADERS,
            json={"to_status": status, "expected_version": version, **values},
        )

    assert change("PICKED_UP", 0, foreign).status_code == 404
    assert change("CREATED", 0).status_code == 422
    assert change("PICKED_UP", 0, courier_id=str(other)).status_code == 422
    assert change("PICKED_UP", 1).status_code == 409
    assert change("PICKED_UP", 0).status_code == 200
    assert change("IN_TRANSIT", 1).status_code == 200
    assert change("FAILED", 2).status_code == 422
    assert change("FAILED", 2, note="Recipient unavailable").status_code == 200
    assert change("IN_TRANSIT", 3).status_code == 200
    assert change("DELIVERED", 4).status_code == 200
    assert not client.get("/my-deliveries").json()["items"]
    assert client.get("/my-deliveries?completed=true").json()["items"][0]["id"] == str(own)

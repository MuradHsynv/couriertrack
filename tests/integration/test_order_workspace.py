import pytest
from sqlalchemy import text


def test_literal_search_counts_and_pages(client, insert_order, insert_courier, session):
    courier = insert_courier()
    first = insert_order(reference="CT-WS1001")
    second = insert_order(status="ASSIGNED", courier_id=courier, reference="CT-WS1002")
    for order_id, name in [(first, "Alicia 100%_"), (second, "Alicia 10000")]:
        session.execute(
            text("UPDATE orders SET recipient_name=:name WHERE id=:id"),
            {"id": order_id, "name": name},
        )

    def query(**kwargs):
        response = client.get("/operations/orders", params=kwargs)
        assert response.status_code == 200
        return response.json()

    result = query(q="ct-ws1", status="ASSIGNED")
    assert result["total"] == 1
    assert result["status_counts"] == {"CREATED": 1, "ASSIGNED": 1}
    assert result["items"][0]["id"] == str(second)
    assert query(q="ALICIA", courier_id=courier)["total"] == 1
    assert query(q="100%_")["total"] == 1
    pages = [query(q="ct-ws1", limit=1, offset=i, sort="recipient") for i in range(2)]
    assert {page["items"][0]["id"] for page in pages} == {str(first), str(second)}
    assert query(q="ct-ws1", offset=20)["total"] == 2
    assert query(q="ct-ws1", status="FAILED")["items"] == []


def test_inclusive_baku_dates(client, session, insert_order):
    for i, instant in enumerate(["2026-01-01 19:59:59+00", "2026-01-01 20:00:00+00"]):
        order_id = insert_order(reference=f"CT-DAY00{i}")
        session.execute(
            text("UPDATE orders SET created_at=:instant WHERE id=:id"),
            {"id": order_id, "instant": instant},
        )
    result = client.get("/operations/orders?q=CT-DAY&start=2026-01-02&end=2026-01-02").json()
    assert [item["reference"] for item in result["items"]] == ["CT-DAY001"]


@pytest.mark.parametrize(
    "query", ["start=2026-01-02&end=2026-01-01", "limit=101", "sort=other", "offset=-1"]
)
def test_workspace_validation(client, query):
    response = client.get(f"/operations/orders?{query}")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

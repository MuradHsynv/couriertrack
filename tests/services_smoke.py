"""Run against a local, disposable services stack with a test dispatcher."""

import json
import os
from http.client import HTTPConnection


def main() -> None:
    if os.getenv("CT_DISPOSABLE_DB") != "yes":
        raise SystemExit("Use the isolated services project only")
    port = int(os.getenv("SERVICES_PORT", "18133"))
    headers = {"Content-Type": "application/json", "X-CT-Request": "1"}

    def request(path, data=None, status=200):
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            conn.request(
                "GET" if data is None else "POST",
                "/api/v1" + path,
                body=json.dumps(data) if data is not None else None,
                headers=headers,
            )
            response = conn.getresponse()
            assert response.status == status, (path, response.status)
            if path == "/auth/login":
                headers["Cookie"] = response.headers["Set-Cookie"].split(";")[0]
            return json.loads(response.read()) if status == 200 else None
        finally:
            conn.close()

    for path in ["/internal/v1/totals", "/auth/internal/sessions", "/internal/v1/events"]:
        request(path, status=404)
    for path in [
        "/reports/history",
        "/operations/orders",
        "/operations/locations",
        "/notifications",
    ]:
        request(path, status=401)
    request(
        "/auth/login",
        {
            "login": os.environ["CT_AUTH_TEST_LOGIN"],
            "password": os.environ["CT_AUTH_TEST_PASSWORD"],
        },
    )
    try:
        orders = request("/operations/orders?limit=1")
        report = request("/reports/orders")
        assert report["total"] == orders["total"]
        for name in ["delivered", "failed", "cancelled"]:
            assert report[name] == orders["status_counts"].get(name.upper(), 0)
        assert request("/reports/history")[0]["day"] == report["day"]
        assert isinstance(request("/operations/locations"), list)
        assert isinstance(request("/notifications"), list)
    finally:
        request("/auth/logout", {})
    request("/reports/history", status=401)
    print("Access, private routes, aggregate counts, history and logout verified")


if __name__ == "__main__":
    main()

"""Run only against a disposable local Compose gateway."""

import http.client
import os


def main() -> None:
    port = int(os.environ.get("WEB_PORT", "8000"))
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)

    def get(path: str) -> http.client.HTTPResponse:
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        return response

    try:
        home = get("/")
        assert home.status == 200
        assert "default-src 'self'" in home.headers["Content-Security-Policy"]
        assert "geolocation=(self)" in home.headers["Permissions-Policy"]
        for prefix in ("", "/api/v1"):
            assert get(prefix + "/internal/v1/notifications/claim").status == 404
        responses = [
            get(("" if i % 2 else "/api/v1") + "/track/ct-local-smoke").status for i in range(24)
        ]
        assert responses[0] == 404
        assert 429 in responses[::2] and 429 in responses[1::2]
        assert set(responses) == {404, 429}
        assert get("/api/v1/health").status == 200
        print("Browser policy, private routes and shared public rate limit passed")
    finally:
        connection.close()


if __name__ == "__main__":
    main()

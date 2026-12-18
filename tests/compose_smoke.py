"""Run against a fresh, isolated Compose project with a disposable database."""

import os
from pathlib import Path

import httpx


def main() -> None:
    url = os.getenv("SMOKE_URL", "http://127.0.0.1:" + os.getenv("WEB_PORT", "8000"))
    with httpx.Client(base_url=url, timeout=10, trust_env=False) as client:
        page = client.get("/")
        page.raise_for_status()
        assert "CourierTrack" in page.text
        assert client.get("/health").json() == {"status": "ok", "db": "ok"}
        assert client.get("/api/v1/health").json()["status"] == "ok"
        assert client.get("/api/v1/orders?limit=0").status_code == 422
        state = Path(os.environ["SMOKE_REFERENCE_FILE"])
        if not state.exists():
            response = client.post(
                "/api/v1/orders",
                json={
                    "recipient_name": "Smoke",
                    "pickup_address": "Test A",
                    "dropoff_address": "Test B",
                },
            )
            response.raise_for_status()
            state.write_text(response.json()["reference"], encoding="utf-8")
        reference = state.read_text(encoding="utf-8")
        public = client.get(f"/track/{reference}").json()
        assert public["reference"] == reference
        assert set(public) == {"reference", "status", "events"}
        print("Web, API, validation, creation and public lookup passed")


if __name__ == "__main__":
    main()

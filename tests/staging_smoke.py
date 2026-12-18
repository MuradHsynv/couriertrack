"""Exercise the private staging edge with full certificate verification."""

import argparse
import ssl
from http.client import HTTPSConnection


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--ca", help="Optional trusted test CA or local certificate file")
    args = parser.parse_args()
    ctx = ssl.create_default_context(cafile=args.ca)
    connection = HTTPSConnection("127.0.0.1", args.port, context=ctx, timeout=8)
    try:
        cases = {
            "/": 200,
            "/api/v1/health": 200,
            "/orders": 401,
            "/api/v1/orders": 401,
            "/api/v1/auth/me": 401,
            "/operations/stops": 401,
            "/internal/v1/notifications/claim": 404,
            "/api/v1/internal/v1/notifications/claim": 404,
            "/demo": 404,
            "/demo.html": 404,
            "/docs": 404,
            "/api/v1/openapi.json": 404,
        }
        for path, status in cases.items():
            connection.request("GET", path)
            response = connection.getresponse()
            response.read()
            if response.status != status:
                raise SystemExit(f"{path} expected {status}, got {response.status}")
        print(f"TLS certificate and {len(cases)} staging routes verified")
    finally:
        connection.close()


if __name__ == "__main__":
    main()

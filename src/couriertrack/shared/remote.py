"""Private JSON calls between the opt-in service processes."""

import json
import os
import secrets
from http.client import HTTPConnection, HTTPException

from fastapi import Header

from couriertrack.shared.errors import AppError

ROLE = os.environ.get("CT_ROLE", "combined")
KEY = os.environ.get("CT_INTERNAL_KEY", "")


def internal(authorization: str = Header("")) -> None:
    if len(KEY) < 32 or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + KEY).encode()
    ):
        raise AppError("FORBIDDEN", "Internal access required.", 403)


def call(host: str, path: str, body=None, cookie: str = ""):
    if len(KEY) < 32:
        raise AppError("UNAVAILABLE", "Missing service credentials.", 503)
    headers = {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"}
    if cookie:
        headers["Cookie"] = cookie
    conn = HTTPConnection(host, 8000, timeout=4)
    try:
        conn.request(
            "GET" if body is None else "POST",
            path,
            body=None if body is None else json.dumps(body),
            headers=headers,
        )
        response = conn.getresponse()
        if response.status == 401:
            raise AppError("SIGN_IN_REQUIRED", "Please sign in.", 401)
        if response.status != 200:
            raise AppError("UNAVAILABLE", "Dependent service unavailable.", 503)
        return json.loads(response.read())
    except (OSError, HTTPException, ValueError) as exc:
        raise AppError("UNAVAILABLE", "Dependent service unavailable.", 503) from exc
    finally:
        conn.close()

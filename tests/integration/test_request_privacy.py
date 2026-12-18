import logging
from unittest.mock import patch

import pytest


@pytest.mark.parametrize(
    ("path", "expected", "template"),
    [
        ("/track/CT-PUBLIC", 200, "/track/{reference}"),
        ("/track/CT-SECRET", 404, "/track/{reference}"),
        ("/unknown/CT-SECRET", 404, "<unmatched>"),
    ],
)
def test_request_privacy(client, insert_order, path, expected, template):
    insert_order(reference="CT-PUBLIC")
    with patch("couriertrack.shared.middleware.logger") as logger:
        response = client.get(path, params={"q": "private-name"})

    assert response.status_code == expected
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["X-Request-ID"]
    assert "CT-SECRET" not in response.text
    assert logger.info.call_args.kwargs["path"] == template
    assert "CT-" not in str(logger.info.call_args)
    assert "private-name" not in str(logger.info.call_args)
    access = logging.getLogger("uvicorn.access")
    record = access.makeRecord(access.name, logging.INFO, "", 0, path, (), None)
    assert not access.filter(record)

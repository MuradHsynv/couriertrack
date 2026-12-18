import logging
import sys
from contextvars import ContextVar
from typing import Any

import structlog

from couriertrack.shared.config import settings

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
actor_ctx: ContextVar[str] = ContextVar("actor", default="system")


def _inject_request_context(
    logger: logging.Logger, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    req_id = request_id_ctx.get()
    if req_id is not None:
        event_dict["request_id"] = req_id
    event_dict["actor"] = actor_ctx.get()
    return event_dict


def _suppress_raw_access(record: logging.LogRecord) -> bool:
    return False


def configure_logging() -> None:
    # RequestContextMiddleware provides a redacted access log. Uvicorn's
    # duplicate access line includes the complete request target.
    logging.getLogger("uvicorn.access").addFilter(_suppress_raw_access)
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
        force=True,
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _inject_request_context,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(module_name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(module_name)

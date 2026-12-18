from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from couriertrack.couriers.api import router as couriers_router
from couriertrack.couriers.shifts import router as shifts_router
from couriertrack.orders.api import router as orders_router
from couriertrack.orders.deliveries import router as deliveries_router
from couriertrack.orders.stops import router as stops_router
from couriertrack.shared.auth import require_dispatcher
from couriertrack.shared.auth import router as auth_router
from couriertrack.shared.config import settings
from couriertrack.shared.db import engine
from couriertrack.shared.errors import AppError
from couriertrack.shared.logging import configure_logging, get_logger
from couriertrack.shared.middleware import RequestContextMiddleware
from couriertrack.shared.remote import ROLE
from couriertrack.tracking.api import router as tracking_router
from couriertrack.tracking.notifications import inbox_router
from couriertrack.tracking.notifications import router as notifications_router
from couriertrack.tracking.public_api import router as public_tracking_router
from couriertrack.web.router import INDEX_HTML, web_router

configure_logging()
logger = get_logger("couriertrack.main")


def _error_payload(
    code: str, message: str, details: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        }
    }


def create_app() -> FastAPI:
    application = FastAPI(
        title="CourierTrack API",
        version=settings.APP_VERSION,
    )
    application.add_middleware(RequestContextMiddleware)
    if ROLE != "combined" and not settings.auth_required:
        raise RuntimeError("Service deployments require authentication")
    if ROLE in {"combined", "identity"}:
        application.include_router(auth_router)
    if ROLE in {"combined", "location"}:
        application.include_router(shifts_router)
    if ROLE in {"combined", "notifications"}:
        application.include_router(inbox_router)
    if ROLE == "reporting":
        from couriertrack.reporting import router as reports

        application.include_router(reports)
    if ROLE == "delivery":
        from couriertrack.service_contracts import router as contracts

        application.include_router(contracts)
    if ROLE in {"combined", "delivery"}:
        application.include_router(notifications_router)
        application.include_router(deliveries_router)
        protected = [Depends(require_dispatcher)]
        application.include_router(couriers_router, dependencies=protected)
        application.include_router(orders_router, dependencies=protected)
        application.include_router(stops_router, dependencies=protected)
        application.include_router(public_tracking_router)
        application.include_router(tracking_router, dependencies=protected)
    # A source checkout retains the semester demo. The API image omits web assets.
    if INDEX_HTML.is_file():
        application.include_router(web_router)

    @application.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.code, exc.message, exc.details),
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        sanitized_errors = [
            {
                "loc": list(err.get("loc", [])),
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                "VALIDATION_ERROR",
                "Request validation failed.",
                {"errors": sanitized_errors},
            ),
        )

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else f"HTTP_{exc.status_code}"
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(code, str(exc.detail)),
        )

    @application.exception_handler(Exception)
    async def handle_unhandled_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", error_type=type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                "INTERNAL_ERROR",
                "An unexpected internal error occurred.",
            ),
        )

    @application.get("/health", tags=["system"])
    def health_check() -> JSONResponse:
        try:
            with engine.connect() as conn:
                conn.execute(text("SET LOCAL statement_timeout = '2000ms'"))
                conn.execute(text("SELECT 1"))
            return JSONResponse(
                status_code=200,
                content={"status": "ok", "db": "ok"},
            )
        except Exception:
            logger.warning("health_check_failed")
            return JSONResponse(
                status_code=503,
                content={"status": "degraded", "db": "down"},
            )

    return application


app = create_app()

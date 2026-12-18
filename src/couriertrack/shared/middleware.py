from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from couriertrack.shared.config import settings
from couriertrack.shared.logging import actor_ctx, get_logger, request_id_ctx

logger = get_logger("couriertrack.http")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        req_id = (request.headers.get("X-Request-ID") or "").strip() or str(uuid4())
        actor = (
            "anonymous"
            if settings.auth_required
            else ((request.headers.get("X-Actor") or "").strip() or "system")
        )

        req_token = request_id_ctx.set(req_id)
        actor_token = actor_ctx.set(actor)
        request.state.request_id = req_id
        request.state.actor = actor

        try:
            response = await call_next(request)
            actor_ctx.set(request.state.actor)
            response.headers["X-Request-ID"] = req_id
            response.headers["Cache-Control"] = "private, no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
            # Log route templates only. Raw paths and queries may contain a public
            # tracking capability, an order identifier or a customer's name.
            route = request.scope.get("route")
            logger.info(
                "http_request",
                method=request.method,
                path=getattr(route, "path", "<unmatched>"),
                status_code=response.status_code,
            )
            return response
        finally:
            request_id_ctx.reset(req_token)
            actor_ctx.reset(actor_token)

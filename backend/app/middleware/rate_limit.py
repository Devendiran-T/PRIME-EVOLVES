"""Basic in-memory/Redis-ready API rate-limiting middleware."""

import time
from collections import defaultdict, deque

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window per-client IP rate limiter."""

    def __init__(self, app) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.url.path in {"/health", "/api/v1/health"}:
            return await call_next(request)

        limit = get_settings().rate_limit_requests_per_minute
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = self._hits[client_ip]

        while window and now - window[0] > 60.0:
            window.popleft()

        if len(window) >= limit:
            return JSONResponse(
                status_code=429,
                content={
                    "error_code": "RATE_LIMIT_EXCEEDED",
                    "message": "Too many requests. Please slow down.",
                    "request_id": getattr(request.state, "request_id", None),
                },
            )

        window.append(now)
        return await call_next(request)

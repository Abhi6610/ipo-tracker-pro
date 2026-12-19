import time
from collections import defaultdict, deque
from typing import Deque, Dict

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple sliding-window in-memory rate limiter (use Redis in multi-worker prod)."""

    def __init__(self, app):
        super().__init__(app)
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._auth_hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        if settings.ENVIRONMENT == "test":
            return await call_next(request)

        path = request.url.path
        if path in ("/health", "/docs", "/openapi.json", "/redoc") or path.startswith("/api/v1/ws"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = 60.0

        is_auth = path.startswith("/api/v1/auth/login") or path.startswith("/api/v1/auth/register")
        bucket = self._auth_hits[client_ip] if is_auth else self._hits[client_ip]
        limit = settings.AUTH_RATE_LIMIT_PER_MINUTE if is_auth else settings.RATE_LIMIT_REQUESTS_PER_MINUTE

        while bucket and now - bucket[0] > window:
            bucket.popleft()

        if len(bucket) >= limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please wait a moment and try again."},
                headers={"Retry-After": "60"},
            )

        bucket.append(now)
        return await call_next(request)

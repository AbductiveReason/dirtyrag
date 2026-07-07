"""Simple in-memory rate limiting middleware for FastAPI.

No Redis dependency. Tracks request counts per IP per endpoint pattern
using a time-windowed counter that resets each minute.
"""


import time
from collections import defaultdict
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limits: dict[str, int] | None = None):
        """
        limits: dict mapping URL path patterns to max requests per minute.
        Example: {"/api/level/": 10, "/api/level/.*/verify": 30}
        Patterns are matched with startswith.
        """
        super().__init__(app)
        self.limits = limits or {}
        # {(ip, pattern): [timestamp, ...]}
        self._counters: dict[tuple[str, str], list] = defaultdict(list)
        self._window = 60  # seconds

    def _get_client_ip(self, request: Request) -> str:
        # Check X-Forwarded-For (behind Traefik/proxy)
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def _get_matching_limit(self, path: str) -> int | None:
        """Find the rate limit for a given path. Most specific match wins."""
        best_match = None
        best_len = 0
        for pattern, limit in self.limits.items():
            if pattern in path and len(pattern) > best_len:
                best_match = limit
                best_len = len(pattern)
        return best_match

    def _is_limited(self, ip: str, pattern: str, limit: int) -> bool:
        """Check if this IP has exceeded the limit for this pattern."""
        now = time.time()
        key = (ip, pattern)
        # Clean old entries
        self._counters[key] = [t for t in self._counters[key] if t > now - self._window]
        if len(self._counters[key]) >= limit:
            return True
        self._counters[key].append(now)
        return False

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        limit = self._get_matching_limit(path)

        if limit is not None:
            ip = self._get_client_ip(request)
            # Find which pattern matched (for the counter key)
            matched_pattern = ""
            for pattern in self.limits:
                if pattern in path:
                    if len(pattern) > len(matched_pattern):
                        matched_pattern = pattern

            if self._is_limited(ip, matched_pattern, limit):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Try again in a minute."},
                )

        return await call_next(request)

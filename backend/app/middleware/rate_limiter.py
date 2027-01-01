"""In-memory rate limiter for authentication routes."""

import threading
import time
from functools import wraps
from typing import Dict, List

from flask import current_app, request

from app.middleware.error_handler import build_error_response


class InMemoryRateLimiter:
    """Thread-safe sliding window rate limiter by client IP address."""

    def __init__(self):
        self._lock = threading.Lock()
        self._hits: Dict[str, List[float]] = {}

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        """Check if request under key exceeds max_requests in window_seconds.

        Returns (is_allowed, retry_after_seconds).
        """
        now = time.time()
        window_start = now - window_seconds

        with self._lock:
            # Purge expired timestamps
            timestamps = self._hits.get(key, [])
            valid_timestamps = [t for t in timestamps if t > window_start]

            if len(valid_timestamps) >= max_requests:
                earliest = valid_timestamps[0]
                retry_after = max(1, int(window_seconds - (now - earliest)))
                self._hits[key] = valid_timestamps
                return False, retry_after

            valid_timestamps.append(now)
            self._hits[key] = valid_timestamps
            return True, 0

    def clear(self) -> None:
        """Clear all stored rate limit records (useful for test isolation)."""
        with self._lock:
            self._hits.clear()


limiter = InMemoryRateLimiter()


def rate_limit(max_requests: int = 10, window_seconds: int = 60):
    """Decorator to enforce request rate limits on an endpoint."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # Allow disabling rate limits during tests unless explicitly tested
            if current_app.config.get("RATELIMIT_DISABLED", False):
                return fn(*args, **kwargs)

            # Resolve client IP (supporting reverse proxies if X-Forwarded-For is set)
            client_ip = (
                request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
                or request.remote_addr
                or "127.0.0.1"
            )
            key = f"{request.endpoint}:{client_ip}"

            allowed, retry_after = limiter.is_allowed(key, max_requests, window_seconds)
            if not allowed:
                return build_error_response(
                    code="rate_limit_exceeded",
                    message="Too many requests. Please try again later.",
                    status_code=429,
                    details={"retry_after_seconds": retry_after},
                )

            return fn(*args, **kwargs)

        return wrapper

    return decorator

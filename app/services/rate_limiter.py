"""
Simple in-memory sliding-window rate limiter, keyed by (ip_address, widget_id).

This is intentionally lightweight (no Redis dependency) so the project runs
with `docker compose up` out of the box. For a multi-instance production
deployment this store should be swapped for Redis (see README).
"""
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, ip_address: str, widget_id: str) -> bool:
        """Returns True if the request is allowed, False if rate-limited."""
        key = (ip_address or "unknown", widget_id)
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > self.window_seconds:
                hits.popleft()
            if len(hits) >= self.max_requests:
                return False
            hits.append(now)
            return True

    def reset(self) -> None:
        """Test helper: clears all recorded hits."""
        with self._lock:
            self._hits.clear()


# Module-level singleton shared across the app process.
_settings_cache = None


def get_rate_limiter() -> RateLimiter:
    global _settings_cache
    from app.config import get_settings

    settings = get_settings()
    if _settings_cache is None or _settings_cache[0] != (
        settings.RATE_LIMIT_MAX_REQUESTS,
        settings.RATE_LIMIT_WINDOW_SECONDS,
    ):
        limiter = RateLimiter(settings.RATE_LIMIT_MAX_REQUESTS, settings.RATE_LIMIT_WINDOW_SECONDS)
        _settings_cache = ((settings.RATE_LIMIT_MAX_REQUESTS, settings.RATE_LIMIT_WINDOW_SECONDS), limiter)
    return _settings_cache[1]

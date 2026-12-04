import time
from collections import defaultdict, deque
from functools import wraps
from threading import Lock
from flask import request, current_app
from app.utils.responses import error_response


class InMemoryRateLimiter:
    def __init__(self):
        self._buckets = defaultdict(deque)
        self._lock = Lock()

    def reset(self):
        with self._lock:
            self._buckets.clear()

    def is_allowed(self, key: str, max_requests: int, window_seconds: int):
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - q[0])))
                return False, retry_after
            q.append(now)
            return True, 0


rate_limiter = InMemoryRateLimiter()


def rate_limit(max_requests: int = 10, window_seconds: int = 60, scope: str = "default"):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if current_app.config.get("TESTING") and not current_app.config.get("ENFORCE_RATE_LIMIT_IN_TESTS"):
                return fn(*args, **kwargs)
            ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
            key = f"{scope}:{ip}"
            allowed, retry_after = rate_limiter.is_allowed(key, max_requests, window_seconds)
            if not allowed:
                return error_response(
                    f"Too many requests. Please try again in {retry_after} seconds.",
                    errors={"retry_after": retry_after},
                    status_code=429,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator

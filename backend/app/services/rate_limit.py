"""In-memory sliding-window login rate limiter (local MVP only, G12/P7).

This protects ``POST /auth/login`` against rapid brute-force bursts inside a
single backend process. Multi-instance production deployments enforce rate
limits at the edge (documented as PROPOSED in ``docs/aws/PROPOSED.md``).
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable


class LoginRateLimiter:
    """Thread-safe sliding-window limiter keyed by client identifier."""

    def __init__(
        self,
        *,
        max_attempts: int = 10,
        window_seconds: float = 60.0,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._clock = clock or time.monotonic
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, bucket: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def check(self, key: str) -> tuple[bool, int]:
        """Return ``(allowed, retry_after_seconds)`` without recording an attempt."""

        now = self._clock()
        with self._lock:
            bucket = self._failures[key]
            self._prune(bucket, now)
            if not bucket:
                self._failures.pop(key, None)
                return True, 0
            if len(bucket) < self.max_attempts:
                return True, 0
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
            return False, retry_after

    def record_failure(self, key: str) -> None:
        """Record one failed login attempt for ``key``."""

        now = self._clock()
        with self._lock:
            bucket = self._failures[key]
            self._prune(bucket, now)
            bucket.append(now)

    def reset(self, key: str) -> None:
        """Clear recorded failures for ``key`` after a successful login."""

        with self._lock:
            self._failures.pop(key, None)

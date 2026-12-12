"""Sliding-window in-process rate limiter. For multi-replica deployments move to Redis."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable

from backend.app.domain import RateLimited


class RateLimiter:
    def __init__(self, limit: int, window_s: float, clock: Callable[[], float] = time.monotonic):
        self.limit, self.window, self.clock = limit, window_s, clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = self.clock()
        q = self._hits[key]
        while q and now - q[0] >= self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise RateLimited("too many requests")
        q.append(now)

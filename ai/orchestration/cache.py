"""Answer cache (C4: 'Serves repeated questions fast'). In-memory LRU + TTL, thread-safe.
The key includes a namespace (index hash + prompt/config version), so any change invalidates old answers."""
from __future__ import annotations

import hashlib
import threading
import time
from collections import OrderedDict
from typing import Any, Callable


class AnswerCache:
    def __init__(self, max_items: int = 1000, ttl_s: float = 3600.0, clock: Callable[[], float] = time.monotonic):
        self.max_items, self.ttl, self.clock = max_items, ttl_s, clock
        self._d: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._lock = threading.Lock()
        self.hits = self.misses = 0

    @staticmethod
    def key(normalized_question: str, namespace: str) -> str:
        return hashlib.sha256(f"{namespace}\x00{normalized_question}".encode()).hexdigest()

    def get(self, key: str):
        with self._lock:
            item = self._d.get(key)
            if item is None or self.clock() - item[0] > self.ttl:
                self._d.pop(key, None); self.misses += 1
                return None
            self._d.move_to_end(key); self.hits += 1
            return item[1]

    def set(self, key: str, value) -> None:
        with self._lock:
            self._d[key] = (self.clock(), value); self._d.move_to_end(key)
            while len(self._d) > self.max_items:
                self._d.popitem(last=False)

    def __len__(self) -> int:
        return len(self._d)

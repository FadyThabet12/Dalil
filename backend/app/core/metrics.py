"""Tiny Prometheus-text metrics registry (no prometheus_client dependency).
Labels are low-cardinality route templates / status codes only: never user content."""
from __future__ import annotations

import threading
from collections import defaultdict


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.counters: dict[tuple[str, tuple], float] = defaultdict(float)
        self.sums: dict[tuple[str, tuple], list[float]] = defaultdict(lambda: [0.0, 0.0])  # [sum, count]

    def inc(self, name: str, value: float = 1.0, **labels: str) -> None:
        with self._lock:
            self.counters[(name, tuple(sorted(labels.items())))] += value

    def observe(self, name: str, value: float, **labels: str) -> None:
        with self._lock:
            s = self.sums[(name, tuple(sorted(labels.items())))]
            s[0] += value; s[1] += 1

    @staticmethod
    def _lbl(labels: tuple) -> str:
        return "{" + ",".join(f'{k}="{v}"' for k, v in labels) + "}" if labels else ""

    def render(self) -> str:
        out = []
        with self._lock:
            for (n, l), v in sorted(self.counters.items()):
                out.append(f"{n}{self._lbl(l)} {v}")
            for (n, l), (s, c) in sorted(self.sums.items()):
                out.append(f"{n}_sum{self._lbl(l)} {s}")
                out.append(f"{n}_count{self._lbl(l)} {c}")
        return "\n".join(out) + "\n"

    def snapshot(self) -> dict:
        with self._lock:
            return {"counters": {f"{n}{self._lbl(l)}": v for (n, l), v in self.counters.items()},
                    "timings": {f"{n}{self._lbl(l)}": {"sum": s, "count": c}
                                for (n, l), (s, c) in self.sums.items()}}

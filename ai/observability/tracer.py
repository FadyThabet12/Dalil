"""Tracer (C4: 'every step sends a span: latency, tokens, cost'). Dependency-free; exports to a sink callback
(the API wires it to Prometheus counters + a structured log line). Never records question/answer text."""
from __future__ import annotations

import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Trace:
    trace_id: str
    clock: Callable[[], float] = time.perf_counter
    spans: dict[str, float] = field(default_factory=dict)
    attrs: dict[str, object] = field(default_factory=dict)

    @contextmanager
    def span(self, name: str):
        t0 = self.clock()
        try:
            yield
        finally:
            self.spans[name] = self.spans.get(name, 0.0) + (self.clock() - t0)

    def summary(self) -> dict:
        return {"trace_id": self.trace_id, "spans_s": {k: round(v, 6) for k, v in self.spans.items()}, **self.attrs}


class Tracer:
    def __init__(self, sink: Callable[[Trace], None] | None = None, clock: Callable[[], float] = time.perf_counter):
        self.sink, self.clock = sink, clock

    def start(self) -> Trace:
        return Trace(uuid.uuid4().hex[:12], self.clock)

    def finish(self, trace: Trace) -> None:
        if self.sink:
            try:
                self.sink(trace)
            except Exception:       # observability must never break answering
                pass


def estimate_cost_usd(usage: dict | None, price_in_per_m: float, price_out_per_m: float) -> float:
    if not usage:
        return 0.0
    return (usage.get("prompt_tokens", 0) * price_in_per_m + usage.get("completion_tokens", 0) * price_out_per_m) / 1e6

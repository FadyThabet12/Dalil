"""Golden set (C4 'Evaluation: golden set + metrics on every change'): a FIXED, stratified, deterministic sample of dev
queries (+ curated unanswerable questions). Built from the dev split only: the official test split is never touched."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Sequence

from ai.contracts import EvalQuery


def stratified_sample(queries: Sequence[EvalQuery], n: int, seed: str = "adip-golden-v1") -> list[EvalQuery]:
    """Deterministic, order-independent; every (dialect, complexity) group present gets at least one item."""
    if n <= 0:
        return []
    groups: dict[tuple, list[EvalQuery]] = defaultdict(list)
    for q in queries:
        groups[(q.dialect, q.complexity)].append(q)
    h = lambda q: hashlib.sha256(f"{seed}:{q.query_id}".encode()).hexdigest()
    for g in groups.values():
        g.sort(key=h)
    total = sum(len(g) for g in groups.values())
    quota = {k: max(1, round(n * len(g) / total)) for k, g in groups.items()}
    picked: list[EvalQuery] = []
    for k in sorted(groups, key=lambda k: (str(k[0]), str(k[1]))):
        picked += groups[k][: quota[k]]
    picked.sort(key=h)
    return picked[:n] if len(picked) > n else picked

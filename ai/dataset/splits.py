"""Evaluation split policy.

ArabicRAGB ships only train/test. We carve a deterministic DEV subset out of
`train` (hash of record id) for tuning. The official `test` split is never used
for tuning; report it separately and only for final numbers.
"""
from __future__ import annotations

import hashlib
from typing import Sequence

from ai.contracts import EvalQuery


def _bucket(query_id: str, seed: str) -> float:
    h = hashlib.sha256(f"{seed}:{query_id}".encode()).hexdigest()
    return int(h[:12], 16) / float(16**12)


def dev_split(
    train_queries: Sequence[EvalQuery], fraction: float = 0.1, seed: str = "adip-dev-v1"
) -> tuple[list[EvalQuery], list[EvalQuery]]:
    """Return (train_rest, dev). Deterministic and independent of input order."""
    if not 0 < fraction < 1:
        raise ValueError("fraction must be in (0, 1)")
    dev, rest = [], []
    for q in train_queries:
        (dev if _bucket(q.query_id, seed) < fraction else rest).append(q)
    return rest, dev

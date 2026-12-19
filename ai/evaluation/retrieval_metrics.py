"""Retrieval metrics with binary relevance. `ranked` = passage ids, best first."""
from __future__ import annotations

import math
from typing import Callable, Iterable, Sequence

from ai.contracts import EvalQuery


def recall_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    return len(rel & set(ranked[:k])) / len(rel) if rel else 0.0


def precision_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    return sum(1 for r in ranked[:k] if r in rel) / k  # divide by k, even if fewer returned


def mrr_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    for i, r in enumerate(ranked[:k], 1):
        if r in rel:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    dcg = sum(1.0 / math.log2(i + 1) for i, r in enumerate(ranked[:k], 1) if r in rel)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
    return dcg / ideal if ideal else 0.0


def hit_rate_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    """1.0 if ANY relevant item is in the top k. (Equals recall@k when there is a single relevant item.)"""
    rel = set(relevant)
    return 1.0 if rel & set(ranked[:k]) else 0.0


_FUNCS = (("recall", recall_at_k), ("precision", precision_at_k), ("hit_rate", hit_rate_at_k),
          ("mrr", mrr_at_k), ("ndcg", ndcg_at_k))


def _per_query(ranked: Sequence[str], rel: Iterable[str], ks: Sequence[int]) -> dict[str, float]:
    rel = tuple(rel)
    return {f"{n}@{k}": fn(ranked, rel, k) for k in ks for n, fn in _FUNCS}


def _mean(rows: list[dict[str, float]]) -> dict[str, float]:
    out = {k: sum(r[k] for r in rows) / len(rows) for k in rows[0]}
    out["n_queries"] = float(len(rows))
    return out


def evaluate_retrieval(search: Callable[[str], Sequence[str]], queries: Sequence[EvalQuery],
                       ks: Sequence[int] = (1, 3, 5, 10)) -> dict[str, float]:
    """`search(query)` returns ranked passage ids (at least max(ks) deep). Higher is better for every key."""
    if not queries:
        raise ValueError("no queries")
    return _mean([_per_query(list(search(q.query)), q.relevant_passage_ids, ks) for q in queries])


def evaluate_detailed(search: Callable[[str], Sequence[str]], queries: Sequence[EvalQuery],
                      ks: Sequence[int] = (1, 3, 5, 10), group_by: Sequence[str] = ("dialect", "complexity")) -> dict:
    """Overall + per-group metrics + the list of FAILED queries.
    A query FAILS when no relevant passage appears in the top max(ks) results; `gold_rank` is the 1-based rank of the
    first relevant passage within the searched depth (None if absent)."""
    if not queries:
        raise ValueError("no queries")
    depth, rows, failures = max(ks), [], []
    groups: dict[str, dict[str, list]] = {g: {} for g in group_by}
    for q in queries:
        ranked = list(search(q.query))
        m = _per_query(ranked, q.relevant_passage_ids, ks)
        rows.append(m)
        for g in group_by:
            groups[g].setdefault(str(getattr(q, g, None)), []).append(m)
        rel = set(q.relevant_passage_ids)
        gold_rank = next((i for i, r in enumerate(ranked[:depth], 1) if r in rel), None)
        if gold_rank is None:
            failures.append({"query_id": q.query_id, "query": q.query, "dialect": q.dialect,
                             "complexity": q.complexity, "gold": list(q.relevant_passage_ids),
                             "top1": ranked[0] if ranked else None, "query_chars": len(q.query)})
    return {"overall": _mean(rows),
            "by_group": {g: {v: _mean(r) for v, r in sorted(d.items())} for g, d in groups.items()},
            "n_failed": len(failures), "failures": failures}

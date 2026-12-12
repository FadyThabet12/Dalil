# """Retrieval metrics with binary relevance. `ranked` = passage ids, best first."""
# from __future__ import annotations

# import math
# from typing import Callable, Iterable, Sequence

# from ai.contracts import EvalQuery


# def recall_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
#     rel = set(relevant)
#     return len(rel & set(ranked[:k])) / len(rel) if rel else 0.0


# def precision_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
#     rel = set(relevant)
#     return sum(1 for r in ranked[:k] if r in rel) / k  # divide by k, even if fewer returned


# def mrr_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
#     rel = set(relevant)
#     for i, r in enumerate(ranked[:k], 1):
#         if r in rel:
#             return 1.0 / i
#     return 0.0


# def ndcg_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
#     rel = set(relevant)
#     dcg = sum(1.0 / math.log2(i + 1) for i, r in enumerate(ranked[:k], 1) if r in rel)
#     ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(rel), k) + 1))
#     return dcg / ideal if ideal else 0.0


# def evaluate_retrieval(search: Callable[[str], Sequence[str]], queries: Sequence[EvalQuery],
#                        ks: Sequence[int] = (1, 3, 5, 10)) -> dict[str, float]:
#     """`search(query)` returns ranked passage ids (at least max(ks) deep)."""
#     if not queries:
#         raise ValueError("no queries")
#     totals: dict[str, float] = {}
#     for q in queries:
#         ranked = list(search(q.query))
#         for k in ks:
#             for name, fn in (("recall", recall_at_k), ("precision", precision_at_k),
#                              ("mrr", mrr_at_k), ("ndcg", ndcg_at_k)):
#                 key = f"{name}@{k}"
#                 totals[key] = totals.get(key, 0.0) + fn(ranked, q.relevant_passage_ids, k)
#     out = {k: v / len(queries) for k, v in totals.items()}
#     out["n_queries"] = float(len(queries))
#     return out
"""Retrieval metrics with binary relevance. Ranked passage IDs are best first."""

from __future__ import annotations

import math
from typing import Callable, Iterable, Sequence

from ai.contracts import EvalQuery


def recall_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    return len(rel & set(ranked[:k])) / len(rel) if rel else 0.0


def precision_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)
    return sum(1 for item in ranked[:k] if item in rel) / k


def mrr_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)

    for i, item in enumerate(ranked[:k], 1):
        if item in rel:
            return 1.0 / i

    return 0.0


def ndcg_at_k(ranked: Sequence[str], relevant: Iterable[str], k: int) -> float:
    rel = set(relevant)

    dcg = sum(
        1.0 / math.log2(i + 1)
        for i, item in enumerate(ranked[:k], 1)
        if item in rel
    )

    ideal = sum(
        1.0 / math.log2(i + 1)
        for i in range(1, min(len(rel), k) + 1)
    )

    return dcg / ideal if ideal else 0.0


def evaluate_retrieval(
    search: Callable[[str], Sequence[str]],
    queries: Sequence[EvalQuery],
    ks: Sequence[int] = (1, 3, 5, 10),
) -> dict[str, float]:

    if not queries:
        raise ValueError("No evaluation queries.")

    if not ks or any(k <= 0 for k in ks):
        raise ValueError("All k values must be positive.")

    totals: dict[str, float] = {}

    metrics = (
        ("recall", recall_at_k),
        ("precision", precision_at_k),
        ("mrr", mrr_at_k),
        ("ndcg", ndcg_at_k),
    )

    for query in queries:
        ranked = list(search(query.query))
        relevant = query.relevant_passage_ids

        for k in ks:
            for name, metric in metrics:
                key = f"{name}@{k}"
                totals[key] = totals.get(key, 0.0) + metric(
                    ranked, relevant, k
                )

    results = {
        key: value / len(queries)
        for key, value in totals.items()
    }

    results["n_queries"] = float(len(queries))

    return results
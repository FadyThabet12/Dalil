"""Chunking-experiment measurements: latency percentiles, chunk statistics, duplicate-parent rate, paired bootstrap.
Retrieval-quality formulas themselves live in retrieval_metrics.py and are NOT redefined here."""
from __future__ import annotations

import random
import statistics
from typing import Sequence

from ai.evaluation.retrieval_metrics import hit_rate_at_k, mrr_at_k, ndcg_at_k, precision_at_k, recall_at_k


def percentile(values: Sequence[float], p: float) -> float:
    """Linear-interpolated percentile, p in [0, 100]."""
    if not values:
        return float("nan")
    s = sorted(values)
    if len(s) == 1:
        return float(s[0])
    pos = (len(s) - 1) * p / 100.0
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return float(s[lo] + (s[hi] - s[lo]) * (pos - lo))


def latency_summary(seconds: Sequence[float]) -> dict:
    ms = [x * 1000.0 for x in seconds]
    return {"mean_ms": statistics.fmean(ms) if ms else float("nan"), "p50_ms": percentile(ms, 50), "p95_ms": percentile(ms, 95),
            "n": len(ms)}


def per_query(ranked: Sequence[str], relevant: Sequence[str], ks: Sequence[int] = (1, 3, 5, 10)) -> dict[str, float]:
    if len(set(ranked)) != len(ranked):
        raise ValueError("ranking contains a duplicate parent id: aggregate by parent BEFORE computing metrics")
    out: dict[str, float] = {}
    for k in ks:
        out[f"recall@{k}"] = recall_at_k(ranked, relevant, k)
        out[f"precision@{k}"] = precision_at_k(ranked, relevant, k)
        out[f"hit_rate@{k}"] = hit_rate_at_k(ranked, relevant, k)
        out[f"mrr@{k}"] = mrr_at_k(ranked, relevant, k)
        out[f"ndcg@{k}"] = ndcg_at_k(ranked, relevant, k)
    return out


def mean_rows(rows: Sequence[dict[str, float]]) -> dict[str, float]:
    if not rows:
        return {}
    out = {k: sum(r[k] for r in rows) / len(rows) for k in rows[0]}
    out["n_queries"] = float(len(rows))
    return out


def duplicate_parent_rate(raw_top_parents: Sequence[Sequence[str]], k: int = 5) -> dict:
    """Over the first k RAW chunk hits per query (before aggregation):
    `slot_waste` = mean fraction of those k slots that repeat a parent already seen higher up;
    `pct_queries_with_duplicate` = share of queries with >= 2 chunks of one parent in the top k."""
    if not raw_top_parents:
        return {"slot_waste": 0.0, "pct_queries_with_duplicate": 0.0}
    waste, dup_q = [], 0
    for parents in raw_top_parents:
        top = list(parents)[:k]
        if not top:
            continue
        uniq = len(set(top))
        waste.append((len(top) - uniq) / len(top))
        dup_q += uniq < len(top)
    return {"slot_waste": statistics.fmean(waste) if waste else 0.0,
            "pct_queries_with_duplicate": dup_q / len(raw_top_parents)}


def chunk_stats(chunks: Sequence, n_parents: int, max_seq_length: int, min_tokens: int = 0, num_special: int = 2) -> dict:
    toks = [c.token_count for c in chunks]
    return {"chunks": len(chunks), "parents": n_parents,
            "avg_chunks_per_parent": len(chunks) / n_parents if n_parents else float("nan"),
            "avg_tokens_per_chunk": statistics.fmean(toks) if toks else float("nan"),
            "p50_tokens": percentile(toks, 50), "p95_tokens": percentile(toks, 95), "max_tokens_seen": max(toks) if toks else 0,
            "pct_truncated": sum(c.truncated for c in chunks) / len(chunks) if chunks else float("nan"),
            "pct_below_min_tokens": (sum(c.token_count - num_special < min_tokens for c in chunks) / len(chunks)) if chunks and min_tokens else 0.0,
            "pct_forced_split": sum(c.forced_split for c in chunks) / len(chunks) if chunks else float("nan"),
            "hard_split_chunks": sum(c.hard_split for c in chunks),
            "parents_split_into_multiple": len({c.passage_id for c in chunks if c.total_chunks > 1}),
            "max_seq_length": max_seq_length}


def length_bucket(content_tokens: int, limit: int) -> str:
    """Bucket by the parent's FULL-passage content tokens relative to the embedder budget."""
    if content_tokens <= limit:
        return f"<= {limit}"
    if content_tokens <= 2 * limit:
        return f"{limit + 1}-{2 * limit}"
    return f"> {2 * limit}"


def paired_bootstrap(base: Sequence[float], other: Sequence[float], n_boot: int = 1000, seed: int = 13,
                     alpha: float = 0.05) -> dict:
    """Paired bootstrap of mean(other - base) over queries (deterministic)."""
    if len(base) != len(other):
        raise ValueError("paired samples must have equal length")
    d = [o - b for b, o in zip(base, other)]
    n = len(d)
    if n == 0:
        return {"mean_delta": float("nan"), "ci_low": float("nan"), "ci_high": float("nan"), "n": 0}
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(d, k=n)) / n for _ in range(n_boot))
    lo, hi = means[int((alpha / 2) * n_boot)], means[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return {"mean_delta": sum(d) / n, "ci_low": lo, "ci_high": hi, "n": n}

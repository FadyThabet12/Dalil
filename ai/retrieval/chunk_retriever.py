"""Parent-aggregating retrieval for CHUNKED indexes (experiment). Chunk hits are grouped by the PARENT passage id with
score = max over its chunks, so every ranking handed to the metrics contains each parent at most once.
Raw (pre-aggregation) hits are kept in the trace so the duplicate-parent rate can be measured."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence

from ai.contracts import RetrievedPassage
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from ai.retrieval.bm25 import BM25Index
from ai.retrieval.hybrid import rrf


@dataclass
class ParentRanking:
    parents: list[str]                                  # unique, best first
    scores: list[float] = field(default_factory=list)
    best_chunk: list[str | None] = field(default_factory=list)
    raw_top_parents: list[str] = field(default_factory=list)   # parent id of each of the first raw chunk hits (with repeats)
    short_list: bool = False                            # fewer unique parents than requested even after widening
    fetched: int = 0


def aggregate_hits(hits) -> list[tuple[str, float, str | None]]:
    """(parent_id, max_score, best_chunk_id), best first; deterministic (stable on first appearance)."""
    best: dict[str, tuple[float, str | None]] = {}
    for h in hits:
        cid = h.payload.get("chunk_id") if h.payload else None
        if h.passage_id not in best or h.score > best[h.passage_id][0]:
            best[h.passage_id] = (h.score, cid)
    return sorted(((pid, s, c) for pid, (s, c) in best.items()), key=lambda t: -t[1])


class ParentAggregatingRetriever:
    def __init__(self, embedder, store, top_k: int = 10, fetch_k: int = 50, max_fetch_k: int = 800,
                 trace_k: int = 5, norm: NormalizationConfig | None = NormalizationConfig(),
                 parent_text: Mapping[str, str] | None = None):
        if top_k < 1:
            raise ValueError("top_k must be >= 1")
        self.embedder, self.store, self.top_k, self.fetch_k, self.max_fetch_k = embedder, store, top_k, fetch_k, max_fetch_k
        self.trace_k, self.norm, self.parent_text = trace_k, norm, parent_text

    def _embed_query(self, query: str) -> list[float]:
        q = normalize_arabic(query, self.norm) if self.norm is not None else query
        enc = getattr(self.embedder, "encode_queries", None)
        return (enc([q]) if enc else self.embedder.encode([q]))[0]

    def rank_parents(self, query: str, n_parents: int | None = None) -> ParentRanking:
        if not query or not query.strip():
            raise ValueError("empty query")
        n = n_parents or self.top_k
        vec = self._embed_query(query)
        k = max(self.fetch_k, n)
        while True:
            hits = self.store.search(vec, k)
            agg = aggregate_hits(hits)
            if len(agg) >= n or len(hits) < k or k >= self.max_fetch_k:
                break
            k = min(k * 2, self.max_fetch_k)                    # widen: many chunks of the same parents crowd the list
        top = agg[:n]
        return ParentRanking([p for p, _, _ in top], [s for _, s, _ in top], [c for _, _, c in top],
                             [h.passage_id for h in hits[: self.trace_k]], len(agg) < n, len(hits))

    def retrieve_ids(self, query: str) -> ParentRanking:
        return self.rank_parents(query, self.top_k)

    def retrieve(self, query: str) -> list[RetrievedPassage]:
        r = self.rank_parents(query, self.top_k)
        out = []
        for i, (pid, sc) in enumerate(zip(r.parents, r.scores), 1):
            txt = (self.parent_text or {}).get(pid)
            if txt is None:
                row = self.store.get(pid) if hasattr(self.store, "get") else None
                txt = (row or {}).get("text", "")
            out.append(RetrievedPassage(pid, txt, sc, i))
        return out


class HybridParentRetriever:
    """Dense (chunks -> parents) + BM25 (passage-level OR chunk-level -> parents) fused with RRF over PARENT ids.
    `chunk_parent=None` means the BM25 index is passage-level (ids are parent ids)."""

    def __init__(self, dense: ParentAggregatingRetriever, bm25: BM25Index, chunk_parent: Mapping[str, str] | None = None,
                 top_k: int = 10, dense_k: int = 50, sparse_k: int = 50, rrf_k: int = 60,
                 weights: Sequence[float] = (1.0, 1.0), sparse_overfetch: int = 10):
        self.dense, self.bm25, self.chunk_parent = dense, bm25, chunk_parent
        self.top_k, self.dense_k, self.sparse_k, self.rrf_k = top_k, dense_k, sparse_k, rrf_k
        self.weights, self.sparse_overfetch = weights, sparse_overfetch

    def _sparse_parents(self, query: str) -> list[str]:
        seen, out = set(), []
        for cid, _ in self.bm25.search(query, self.sparse_k * (self.sparse_overfetch if self.chunk_parent else 1)):
            pid = self.chunk_parent[cid] if self.chunk_parent else cid
            if pid not in seen:
                seen.add(pid); out.append(pid)
                if len(out) >= self.sparse_k:
                    break
        return out

    def retrieve_ids(self, query: str) -> ParentRanking:
        d = self.dense.rank_parents(query, self.dense_k)
        fused = rrf([d.parents, self._sparse_parents(query)], self.rrf_k, self.weights)
        top = [pid for pid, _ in fused][: self.top_k]
        return ParentRanking(top, [], [], d.raw_top_parents, d.short_list, d.fetched)

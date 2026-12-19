"""Hybrid retrieval = dense (vector) + sparse (BM25) fused with Reciprocal Rank Fusion."""
from __future__ import annotations

from typing import Mapping, Sequence

from ai.contracts import PreparedPassage, RetrievedPassage
from ai.retrieval.bm25 import BM25Index
from ai.retrieval.retriever import Reranker, Retriever


def rrf(rankings: Sequence[Sequence[str]], k: int = 60, weights: Sequence[float] | None = None) -> list[tuple[str, float]]:
    """score(d) = sum_i w_i / (k + rank_i(d)). Rank-based, so dense/BM25 score scales don't matter."""
    w = list(weights) if weights is not None else [1.0] * len(rankings)
    scores: dict[str, float] = {}
    for wi, ranking in zip(w, rankings):
        for r, pid in enumerate(ranking, 1):
            scores[pid] = scores.get(pid, 0.0) + wi / (k + r)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


class HybridRetriever:
    """Same `.retrieve(query)` interface as Retriever, so the orchestrator can use either."""

    def __init__(self, dense: Retriever, bm25: BM25Index, passages: Mapping[str, PreparedPassage], top_k: int = 5,
                 dense_k: int = 50, sparse_k: int = 50, rrf_k: int = 60, weights: Sequence[float] = (1.0, 1.0),
                 reranker: Reranker | None = None, rerank_candidates: int = 20):
        self.dense, self.bm25, self.passages = dense, bm25, passages
        self.top_k, self.dense_k, self.sparse_k, self.rrf_k, self.weights = top_k, dense_k, sparse_k, rrf_k, weights
        self.reranker, self.rerank_candidates = reranker, rerank_candidates

    def retrieve(self, query: str) -> list[RetrievedPassage]:
        return self.retrieve_with_signals(query)[0]

    def retrieve_with_signals(self, query: str) -> tuple[list[RetrievedPassage], dict]:
        d = self.dense.candidates(query, self.dense_k)          # raises ValueError on empty query
        s = self.bm25.search(query, self.sparse_k)
        fused = rrf([[c.passage_id for c in d], [pid for pid, _ in s]], self.rrf_k, self.weights)
        by_dense = {c.passage_id: c for c in d}
        n = self.rerank_candidates if self.reranker else self.top_k
        out: list[RetrievedPassage] = []
        for pid, score in fused:
            if len(out) >= n:
                break
            if pid in by_dense:
                c = by_dense[pid]
                out.append(RetrievedPassage(pid, c.text, score, len(out) + 1, c.title, c.metadata))
            elif pid in self.passages:                           # found by BM25 only
                p = self.passages[pid]
                meta = {k: v for k, v in (("source_url", p.source_url), ("source_category", p.source_category)) if v}
                out.append(RetrievedPassage(pid, p.original_text, score, len(out) + 1, p.title, meta))
        if self.reranker:
            out = self.reranker.rerank(query, out)
        signals = {"dense_top1": d[0].score if d else None, "n_candidates": len(d)}
        return [RetrievedPassage(c.passage_id, c.text, c.score, i + 1, c.title, c.metadata)
                for i, c in enumerate(out[: self.top_k])], signals

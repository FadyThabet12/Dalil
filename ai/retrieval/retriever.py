"""Semantic retrieval (Member 3): query -> normalise -> embed -> store search -> optional rerank.

The query is normalised with the SAME NormalizationConfig used to prepare passages (the indexer embeds
`normalized_text`), otherwise queries and passages live in slightly different text spaces.
"""
from __future__ import annotations

from typing import Protocol, Sequence

from ai.contracts import RetrievedPassage
from ai.embeddings.base import Embedder
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from ai.retrieval.store import VectorStore


class Reranker(Protocol):
    def rerank(self, query: str, passages: Sequence[RetrievedPassage]) -> list[RetrievedPassage]: ...


class Retriever:
    def __init__(self, embedder: Embedder, store: VectorStore, top_k: int = 5,
                 min_score: float | None = None, reranker: Reranker | None = None,
                 candidate_k: int | None = None, norm: NormalizationConfig | None = NormalizationConfig()):
        if top_k < 1:
            raise ValueError("top_k must be >= 1")
        self.embedder, self.store = embedder, store
        self.top_k, self.min_score, self.reranker, self.norm = top_k, min_score, reranker, norm
        self.candidate_k = candidate_k or (top_k * 4 if reranker else top_k)

    def _embed_query(self, query: str) -> list[float]:
        q = normalize_arabic(query, self.norm) if self.norm is not None else query
        enc = getattr(self.embedder, "encode_queries", None)   # models with query instructions/prefixes
        return (enc([q]) if enc else self.embedder.encode([q]))[0]

    def candidates(self, query: str, k: int) -> list[RetrievedPassage]:
        """Dense candidates (deduplicated by passage id, min-score filtered), ranks 1..n, NO rerank."""
        if not query or not query.strip():
            raise ValueError("empty query")
        hits = self.store.search(self._embed_query(query), k)
        seen: set[str] = set()
        out: list[RetrievedPassage] = []
        for h in hits:
            if h.passage_id in seen:
                continue
            if self.min_score is not None and h.score < self.min_score:
                continue
            seen.add(h.passage_id)
            p = h.payload
            out.append(RetrievedPassage(
                passage_id=h.passage_id, text=p.get("text", ""), score=h.score, rank=len(out) + 1,
                title=p.get("title"),
                metadata={k2: p.get(k2) for k2 in ("source_url", "source_category") if p.get(k2)}))
        return out

    def retrieve_with_signals(self, query: str) -> tuple[list[RetrievedPassage], dict]:
        """Also returns `dense_top1`: best raw cosine score BEFORE reranking (used by the out-of-scope gate)."""
        cands = self.candidates(query, self.candidate_k)
        signals = {"dense_top1": cands[0].score if cands else None, "n_candidates": len(cands)}
        if self.reranker:
            cands = self.reranker.rerank(query, cands)
        return [RetrievedPassage(c.passage_id, c.text, c.score, i + 1, c.title, c.metadata)
                for i, c in enumerate(cands[: self.top_k])], signals

    def retrieve(self, query: str) -> list[RetrievedPassage]:
        return self.retrieve_with_signals(query)[0]

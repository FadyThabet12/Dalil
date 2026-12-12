# """Semantic retrieval (Member 3): query -> embed -> store search -> optional rerank."""
# from __future__ import annotations

# from typing import Protocol, Sequence

# from ai.contracts import RetrievedPassage
# from ai.embeddings.base import Embedder
# from ai.retrieval.store import VectorStore


# class Reranker(Protocol):
#     def rerank(self, query: str, passages: Sequence[RetrievedPassage]) -> list[RetrievedPassage]: ...


# class Retriever:
#     def __init__(self, embedder: Embedder, store: VectorStore, top_k: int = 5,
#                  min_score: float | None = None, reranker: Reranker | None = None,
#                  candidate_k: int | None = None):
#         if top_k < 1:
#             raise ValueError("top_k must be >= 1")
#         self.embedder, self.store = embedder, store
#         self.top_k, self.min_score, self.reranker = top_k, min_score, reranker
#         self.candidate_k = candidate_k or (top_k * 4 if reranker else top_k)

#     def retrieve(self, query: str) -> list[RetrievedPassage]:
#         if not query or not query.strip():
#             raise ValueError("empty query")
#         vec = self.embedder.encode([query])[0]
#         hits = self.store.search(vec, self.candidate_k)
#         seen: set[str] = set()
#         cands: list[RetrievedPassage] = []
#         for h in hits:  # drop duplicate passage ids, then low-score hits
#             if h.passage_id in seen:
#                 continue
#             if self.min_score is not None and h.score < self.min_score:
#                 continue
#             seen.add(h.passage_id)
#             p = h.payload
#             cands.append(RetrievedPassage(
#                 passage_id=h.passage_id, text=p.get("text", ""), score=h.score, rank=0,
#                 title=p.get("title"),
#                 metadata={k: p.get(k) for k in ("source_url", "source_category") if p.get(k)},
#             ))
#         if self.reranker:
#             cands = self.reranker.rerank(query, cands)
#         return [RetrievedPassage(c.passage_id, c.text, c.score, i + 1, c.title, c.metadata)
#                 for i, c in enumerate(cands[: self.top_k])]

"""Semantic retrieval (Member 3): query -> embed -> store search -> optional rerank."""

from __future__ import annotations

from typing import Protocol, Sequence

from ai.contracts import RetrievedPassage
from ai.embeddings.base import Embedder
from ai.retrieval.store import VectorStore


class Reranker(Protocol):
    def rerank(
        self,
        query: str,
        passages: Sequence[RetrievedPassage],
    ) -> list[RetrievedPassage]: ...


class Retriever:
    def __init__(
        self,
        embedder: Embedder,
        store: VectorStore,
        top_k: int = 5,
        min_score: float | None = None,
        reranker: Reranker | None = None,
        candidate_k: int | None = None,
    ):
        if top_k < 1:
            raise ValueError("top_k must be >= 1")

        if candidate_k is not None and candidate_k < 1:
            raise ValueError("candidate_k must be >= 1")

        self.embedder = embedder
        self.store = store
        self.top_k = top_k
        self.min_score = min_score
        self.reranker = reranker
        self.candidate_k = (
            candidate_k if candidate_k is not None
            else top_k * 4 if reranker else top_k
        )

    def retrieve(self, query: str) -> list[RetrievedPassage]:
        if not query or not query.strip():
            raise ValueError("empty query")

        vectors = self.embedder.encode([query])

        if len(vectors) != 1:
            raise ValueError("embedder returned an unexpected number of vectors")

        vector = vectors[0]

        if len(vector) != self.embedder.dim:
            raise ValueError("query embedding dimension mismatch")

        hits = self.store.search(vector, self.candidate_k)

        seen: set[str] = set()
        candidates: list[RetrievedPassage] = []

        for hit in hits:
            if hit.passage_id in seen:
                continue

            if self.min_score is not None and hit.score < self.min_score:
                continue

            seen.add(hit.passage_id)
            payload = hit.payload

            candidates.append(
                RetrievedPassage(
                    passage_id=hit.passage_id,
                    text=payload.get("text", ""),
                    score=hit.score,
                    rank=0,
                    title=payload.get("title"),
                    metadata={
                        key: payload.get(key)
                        for key in ("source_url", "source_category")
                        if payload.get(key)
                    },
                )
            )

        if self.reranker:
            candidates = self.reranker.rerank(query, candidates)

        return [
            RetrievedPassage(
                passage_id=item.passage_id,
                text=item.text,
                score=item.score,
                rank=index + 1,
                title=item.title,
                metadata=item.metadata,
            )
            for index, item in enumerate(candidates[:self.top_k])
        ]

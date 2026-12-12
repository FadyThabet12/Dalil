"""Optional cross-encoder reranker (Member 3). Enable ONLY if an experiment shows it helps."""
from __future__ import annotations

from typing import Callable, Sequence

from ai.contracts import RetrievedPassage


class CrossEncoderReranker:
    """`predict(pairs) -> scores`. Default loads a sentence-transformers CrossEncoder lazily.
    Model choice (e.g. a multilingual bge-reranker) must be validated on Arabic dev data first."""

    def __init__(self, model_id: str | None = None,
                 predict: Callable[[list[tuple[str, str]]], Sequence[float]] | None = None):
        if predict is None:
            if not model_id:
                raise ValueError("model_id or predict required")
            from sentence_transformers import CrossEncoder  # lazy
            predict = CrossEncoder(model_id).predict
        self.model_id, self._predict = model_id, predict

    def rerank(self, query: str, passages: Sequence[RetrievedPassage]) -> list[RetrievedPassage]:
        if not passages:
            return []
        scores = self._predict([(query, p.text) for p in passages])
        order = sorted(range(len(passages)), key=lambda i: (-float(scores[i]), i))   # stable
        return [RetrievedPassage(passages[i].passage_id, passages[i].text, float(scores[i]), 0,
                                 passages[i].title, passages[i].metadata) for i in order]


"""Embedding interface (Member 2). Implementations must return L2-normalised vectors."""

from __future__ import annotations

import hashlib
import math
from typing import Protocol, Sequence


class Embedder(Protocol):
    model_id: str
    dim: int

    def encode(self, texts: Sequence[str]) -> list[list[float]]: ...


def _l2(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    return vector if norm == 0 else [value / norm for value in vector]


class HashingEmbedder:
    """Deterministic character-trigram hashing embedder for tests and CI only."""

    def __init__(
        self,
        dim: int = 256,
        model_id: str = "hashing-trigram-test",
    ):
        self.dim = dim
        self.model_id = model_id

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        results = []

        for text in texts:
            vector = [0.0] * self.dim
            padded = f" {text} "

            for i in range(max(1, len(padded) - 2)):
                trigram = padded[i:i + 3]
                hashed = int(
                    hashlib.md5(trigram.encode("utf-8")).hexdigest()[:8],
                    16,
                )
                vector[hashed % self.dim] += 1.0

            results.append(_l2(vector))

        return results


class SentenceTransformerEmbedder:
    """Multilingual Sentence Transformer with a pinned model revision."""

    DEFAULT_MODEL = (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
    DEFAULT_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"

    def __init__(
        self,
        model_id: str = DEFAULT_MODEL,
        revision: str = DEFAULT_REVISION,
        batch_size: int = 64,
        device: str | None = None,
    ):
        if batch_size <= 0:
            raise ValueError("Batch size must be positive")

        from sentence_transformers import SentenceTransformer

        self.model_id = model_id
        self.revision = revision
        self.batch_size = batch_size

        self._model = SentenceTransformer(
            model_id,
            revision=revision,
            device=device,
        )

        self.dim = int(self._model.get_embedding_dimension())

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []

        embeddings = self._model.encode(
            list(texts),
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return [
            [float(value) for value in row]
            for row in embeddings
        ]

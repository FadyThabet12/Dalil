"""Embedding interface (Member 2). Implementations must return L2-normalised vectors."""
from __future__ import annotations

import hashlib
import math
from typing import Protocol, Sequence


class Embedder(Protocol):
    model_id: str
    dim: int

    def encode(self, texts: Sequence[str]) -> list[list[float]]: ...


def _l2(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v))
    return v if n == 0 else [x / n for x in v]


class HashingEmbedder:
    """Deterministic char-trigram hashing embedder. FOR TESTS/CI ONLY, not a
    quality model: it lets the whole pipeline run offline without downloads."""

    def __init__(self, dim: int = 256, model_id: str = "hashing-trigram-test"):
        self.dim, self.model_id = dim, model_id

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * self.dim
            padded = f" {t} "
            for i in range(max(1, len(padded) - 2)):
                g = padded[i : i + 3]
                h = int(hashlib.md5(g.encode()).hexdigest()[:8], 16)
                v[h % self.dim] += 1.0
            out.append(_l2(v))
        return out


class SentenceTransformerEmbedder:
    """Real model wrapper (requires sentence-transformers; untested offline).
    Default per the project spec: paraphrase-multilingual-MiniLM-L12-v2 (dim 384).
    Models such as BGE-M3 / e5 may need query/passage prefixes: check the model card."""

    def __init__(
        self,
        model_id: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        batch_size: int = 64,
        device: str | None = None,
        query_prefix: str = "",
        passage_prefix: str = "",
    ):
        from sentence_transformers import SentenceTransformer  # lazy

        self.model_id = model_id
        self._m = SentenceTransformer(model_id, device=device)
        self._bs = batch_size
        self._qp, self._pp = query_prefix, passage_prefix   # e.g. e5 needs 'query: ' / 'passage: '
        # sentence-transformers renamed this method; support both so neither old nor new releases warn or break
        dim_fn = getattr(self._m, "get_embedding_dimension", None) or self._m.get_sentence_embedding_dimension
        self.dim = int(dim_fn())

    def encode_queries(self, texts: Sequence[str]) -> list[list[float]]:
        return self._encode([self._qp + t for t in texts])

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        """Passage-side encoding."""
        return self._encode([self._pp + t for t in texts])

    def _encode(self, texts: Sequence[str]) -> list[list[float]]:
        arr = self._m.encode(
            list(texts), batch_size=self._bs, normalize_embeddings=True, show_progress_bar=False
        )
        return [list(map(float, row)) for row in arr]
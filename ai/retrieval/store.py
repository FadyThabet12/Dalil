"""Vector store interface, in-memory implementation (tests) and Qdrant implementation."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Mapping, Protocol, Sequence

_NS = uuid.UUID("6f1c2a54-0b8e-4d6a-9d57-0a7d5e0c1a11")  # fixed namespace -> stable point ids


def point_id(passage_id: str) -> str:
    """Deterministic UUID per passage_id => re-indexing is idempotent (no duplicates)."""
    return str(uuid.uuid5(_NS, passage_id))


@dataclass(frozen=True)
class StoreHit:
    passage_id: str
    score: float
    payload: Mapping[str, Any]


class VectorStore(Protocol):
    def ensure_collection(self, dim: int) -> None: ...
    def upsert(self, ids: Sequence[str], vectors: Sequence[Sequence[float]],
               payloads: Sequence[Mapping[str, Any]]) -> None: ...
    def search(self, vector: Sequence[float], limit: int) -> list[StoreHit]: ...
    def count(self) -> int: ...
    def dim(self) -> int | None: ...
    def get(self, passage_id: str) -> Mapping[str, Any] | None: ...


class InMemoryVectorStore:
    def __init__(self) -> None:
        self._rows: dict[str, tuple[list[float], Mapping[str, Any]]] = {}
        self._dim: int | None = None

    def ensure_collection(self, dim: int) -> None:
        if self._dim not in (None, dim):
            raise ValueError(f"collection dim {self._dim} != {dim}")
        self._dim = dim

    def upsert(self, ids, vectors, payloads) -> None:
        for i, v, p in zip(ids, vectors, payloads, strict=True):
            if self._dim is not None and len(v) != self._dim:
                raise ValueError("vector dimension mismatch")
            self._rows[i] = (list(v), p)

    def search(self, vector, limit) -> list[StoreHit]:
        scored = [
            StoreHit(p["passage_id"], sum(a * b for a, b in zip(v, vector)), p)
            for v, p in self._rows.values()
        ]
        scored.sort(key=lambda h: (-h.score, h.passage_id))  # deterministic tie-break
        return scored[:limit]

    def count(self) -> int:
        return len(self._rows)

    def get(self, passage_id):
        row = self._rows.get(point_id(passage_id))
        return row[1] if row else None

    def dim(self) -> int | None:
        return self._dim


class QdrantVectorStore:
    """Qdrant adapter (requires qdrant-client; NOT tested offline. Verify against a live Qdrant)."""

    def __init__(self, url: str, collection: str, api_key: str | None = None):
        from qdrant_client import QdrantClient  # lazy

        self._c = QdrantClient(url=url, api_key=api_key)
        self._name = collection

    def ensure_collection(self, dim: int) -> None:
        from qdrant_client.models import Distance, VectorParams

        if not self._c.collection_exists(self._name):
            self._c.create_collection(
                self._name, vectors_config=VectorParams(size=dim, distance=Distance.COSINE)
            )
        elif self.dim() != dim:
            raise ValueError(f"existing collection dim {self.dim()} != {dim}")

    def upsert(self, ids, vectors, payloads) -> None:
        from qdrant_client.models import PointStruct

        self._c.upsert(
            self._name,
            points=[PointStruct(id=i, vector=list(v), payload=dict(p))
                    for i, v, p in zip(ids, vectors, payloads, strict=True)],
            wait=True,
        )

    def search(self, vector, limit) -> list[StoreHit]:
        res = self._c.query_points(self._name, query=list(vector), limit=limit, with_payload=True)
        return [StoreHit(h.payload["passage_id"], float(h.score), h.payload) for h in res.points]

    def count(self) -> int:
        return int(self._c.count(self._name, exact=True).count)

    def get(self, passage_id):
        pts = self._c.retrieve(self._name, ids=[point_id(passage_id)], with_payload=True)
        return dict(pts[0].payload) if pts else None

    def dim(self) -> int | None:
        info = self._c.get_collection(self._name)
        return int(info.config.params.vectors.size)


class NumpyVectorStore(InMemoryVectorStore):
    """Matrix-based store for fast offline evaluation of 10k+ passages (needs numpy)."""

    def __init__(self) -> None:
        super().__init__()
        self._mat = None
        self._keys: list[str] = []

    def upsert(self, ids, vectors, payloads) -> None:
        super().upsert(ids, vectors, payloads)
        self._mat = None  # invalidate cache

    def _build(self):
        import numpy as np
        self._keys = sorted(self._rows)                       # deterministic order
        self._mat = np.asarray([self._rows[k][0] for k in self._keys], dtype="float32")

    def search(self, vector, limit) -> list[StoreHit]:
        import numpy as np
        if self._mat is None:
            self._build()
        scores = self._mat @ np.asarray(vector, dtype="float32")
        top = np.argsort(-scores, kind="stable")[:limit]
        return [StoreHit(self._rows[self._keys[i]][1]["passage_id"], float(scores[i]),
                         self._rows[self._keys[i]][1]) for i in top]

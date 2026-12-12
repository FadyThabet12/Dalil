"""Offline, developer-controlled indexing (never exposed as a user API)."""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import Sequence

from ai.contracts import PreparedPassage
from ai.embeddings.base import Embedder
from ai.retrieval.store import VectorStore, point_id


@dataclass(frozen=True)
class IndexManifest:
    dataset_revision: str
    preprocessing_version: str
    embedding_model: str
    embedding_dim: int
    passage_count: int
    content_hash: str   # hash of sorted (passage_id, normalized_text) -> detects corpus drift

    def to_dict(self) -> dict:
        return asdict(self)


def content_hash(passages: Sequence[PreparedPassage]) -> str:
    h = hashlib.sha256()
    for p in sorted(passages, key=lambda p: p.passage_id):
        h.update(p.passage_id.encode()); h.update(b"\x00"); h.update(p.normalized_text.encode()); h.update(b"\x01")
    return h.hexdigest()



def index_passages(
    passages: Sequence[PreparedPassage],
    embedder: Embedder,
    store: VectorStore,
    batch_size: int = 64,
) -> IndexManifest:
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")

    if not passages:
        raise ValueError("nothing to index")

    if len({p.passage_id for p in passages}) != len(passages):
        raise ValueError("duplicate passage_id in input; deduplicate first")

    revs = {p.dataset_revision for p in passages}
    vers = {p.preprocessing_version for p in passages}

    if len(revs) != 1 or len(vers) != 1:
        raise ValueError(
            "mixed dataset revisions / preprocessing versions"
        )

    store.ensure_collection(embedder.dim)

    for i in range(0, len(passages), batch_size):
        batch = passages[i:i + batch_size]

        vectors = embedder.encode(
            [p.normalized_text for p in batch]
        )

        if len(vectors) != len(batch):
            raise ValueError("embedder returned wrong number of vectors")

        if any(len(vector) != embedder.dim for vector in vectors):
            raise ValueError("embedder returned wrong dimension")

        store.upsert(
            [point_id(p.passage_id) for p in batch],
            vectors,
            [
                {
                    "passage_id": p.passage_id,
                    "text": p.original_text,
                    "title": p.title,
                    "source_url": p.source_url,
                    "source_category": p.source_category,
                    "dataset_revision": p.dataset_revision,
                }
                for p in batch
            ],
        )

    return IndexManifest(
        next(iter(revs)),
        next(iter(vers)),
        embedder.model_id,
        embedder.dim,
        len(passages),
        content_hash(passages),
    )
def validate_index(store: VectorStore, manifest: IndexManifest) -> list[str]:
    """Return a list of problems (empty == consistent)."""
    problems = []
    if store.count() != manifest.passage_count:
        problems.append(f"count {store.count()} != manifest {manifest.passage_count}")
    if store.dim() != manifest.embedding_dim:
        problems.append(f"dim {store.dim()} != manifest {manifest.embedding_dim}")
    return problems

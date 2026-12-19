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


def index_passages(passages: Sequence[PreparedPassage], embedder: Embedder,
                   store: VectorStore, batch_size: int = 64) -> IndexManifest:
    if len({p.passage_id for p in passages}) != len(passages):
        raise ValueError("duplicate passage_id in input; deduplicate first")
    if not passages:
        raise ValueError("nothing to index")
    revs = {p.dataset_revision for p in passages}
    vers = {p.preprocessing_version for p in passages}
    if len(revs) != 1 or len(vers) != 1:
        raise ValueError("mixed dataset revisions / preprocessing versions")
    store.ensure_collection(embedder.dim)
    for i in range(0, len(passages), batch_size):
        batch = passages[i : i + batch_size]
        vecs = embedder.encode([p.normalized_text for p in batch])
        if any(len(v) != embedder.dim for v in vecs):
            raise ValueError("embedder returned wrong dimension")
        store.upsert(
            [point_id(p.passage_id) for p in batch], vecs,
            [{"passage_id": p.passage_id, "text": p.clean_text or p.original_text, "title": p.title,
              "source_url": p.source_url, "source_category": p.source_category,
              "dataset_revision": p.dataset_revision, "preprocessing_version": p.preprocessing_version,
              "embedding_model": embedder.model_id} for p in batch],
        )
    return IndexManifest(next(iter(revs)), next(iter(vers)), embedder.model_id,
                         embedder.dim, len(passages), content_hash(passages))


def validate_index(store: VectorStore, manifest: IndexManifest) -> list[str]:
    """Return a list of problems (empty == consistent)."""
    problems = []
    if store.count() != manifest.passage_count:
        problems.append(f"count {store.count()} != manifest {manifest.passage_count}")
    if store.dim() != manifest.embedding_dim:
        problems.append(f"dim {store.dim()} != manifest {manifest.embedding_dim}")
    return problems


@dataclass
class ValidationOutcome:
    errors: list[str]
    warnings: list[str]

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_index_deep(store: VectorStore, manifest: IndexManifest, *,
                        passages: Sequence[PreparedPassage] | None = None,
                        embedder: Embedder | None = None,
                        expected: dict | None = None, sample: int = 25) -> ValidationOutcome:
    """Full consistency check.
    - basic: count + dimension vs manifest
    - expected: dataset_revision / preprocessing_version / embedding_model / content_hash equality
    - passages: recomputed content hash and count vs manifest
    - sample (needs passages + embedder): for a deterministic sample, the stored payload text must equal the
      original text (catches encoding corruption), revision/preprocessing fields must match, and searching with the
      passage's own embedding must return it in the top 3 (proves vectors exist and are searchable).
    Payload fields missing from older indexes are WARNINGS (unverifiable), not errors: re-index only if you need them."""
    errors = list(validate_index(store, manifest))
    warnings: list[str] = []
    for k, want in (expected or {}).items():
        have = getattr(manifest, k, None)
        if have != want:
            errors.append(f"manifest {k}={have!r} != expected {want!r}")
    if passages is not None:
        if len(passages) != manifest.passage_count:
            errors.append(f"passages given: {len(passages)} != manifest {manifest.passage_count}")
        if content_hash(passages) != manifest.content_hash:
            errors.append("content hash of passages differs from manifest (corpus changed since indexing)")
    if embedder is not None and embedder.model_id != manifest.embedding_model:
        errors.append(f"embedder {embedder.model_id!r} != manifest model {manifest.embedding_model!r}")
    if passages and embedder is not None and embedder.model_id == manifest.embedding_model:
        pick = sorted(passages, key=lambda p: hashlib.sha256(p.passage_id.encode()).hexdigest())[:sample]
        vecs = embedder.encode([p.normalized_text for p in pick])
        for p, v in zip(pick, vecs):
            payload = store.get(p.passage_id)
            if payload is None:
                errors.append(f"{p.passage_id}: missing from store"); continue
            if payload.get("text") != (p.clean_text or p.original_text):
                errors.append(f"{p.passage_id}: stored text differs from the prepared text (encoding corruption?)")
            for field, want in (("dataset_revision", manifest.dataset_revision),
                                ("preprocessing_version", manifest.preprocessing_version),
                                ("embedding_model", manifest.embedding_model)):
                if field not in payload:
                    msg = f"payload field {field!r} absent (index predates it; unverifiable)"
                    if msg not in warnings: warnings.append(msg)
                elif payload[field] != want:
                    errors.append(f"{p.passage_id}: payload {field}={payload[field]!r} != {want!r}")
            if p.passage_id not in [h.passage_id for h in store.search(v, 3)]:
                errors.append(f"{p.passage_id}: own vector does not retrieve it (missing/wrong vector?)")
    return ValidationOutcome(errors, warnings)


# ------------------------------------------------------------------------------------------------------------------
# EXPERIMENT (chunking): index CHUNKS. `index_passages` above is intentionally untouched.
# Point id = chunk_id; payload.passage_id = PARENT dataset id so every store hit maps back to ground truth/citations.
# ------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class ChunkIndexManifest:
    dataset_revision: str
    preprocessing_version: str
    chunking_version: str
    embedding_model: str
    embedding_dim: int
    chunk_count: int
    passage_count: int
    content_hash: str   # hash of sorted (chunk_id, normalized_text)

    def to_dict(self) -> dict:
        return asdict(self)


def chunk_content_hash(chunks: Sequence) -> str:
    h = hashlib.sha256()
    for c in sorted(chunks, key=lambda c: c.chunk_id):
        h.update(c.chunk_id.encode()); h.update(b"\x00"); h.update(c.normalized_text.encode()); h.update(b"\x01")
    return h.hexdigest()


def index_chunks(chunks: Sequence, embedder: Embedder, store: VectorStore, batch_size: int = 64) -> ChunkIndexManifest:
    if not chunks:
        raise ValueError("nothing to index")
    if len({c.chunk_id for c in chunks}) != len(chunks):
        raise ValueError("duplicate chunk_id in input")
    if any(not c.normalized_text.strip() for c in chunks):
        raise ValueError("empty normalized_text chunk (would embed an empty string)")
    revs, pres, vers = ({getattr(c, f) for c in chunks} for f in ("dataset_revision", "preprocessing_version", "chunking_version"))
    if len(revs) != 1 or len(pres) != 1 or len(vers) != 1:
        raise ValueError("mixed dataset revisions / preprocessing versions / chunking versions")
    store.ensure_collection(embedder.dim)
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        vecs = embedder.encode([c.normalized_text for c in batch])
        if any(len(v) != embedder.dim for v in vecs):
            raise ValueError("embedder returned wrong dimension")
        store.upsert(
            [c.chunk_id for c in batch], vecs,
            [{"passage_id": c.passage_id, "chunk_id": c.chunk_id, "chunk_index": c.chunk_index,
              "total_chunks": c.total_chunks, "start_char": c.start_char, "end_char": c.end_char,
              "text": c.clean_text, "title": c.title, "source_url": c.source_url,
              "source_category": c.source_category, "dataset_revision": c.dataset_revision,
              "preprocessing_version": c.preprocessing_version, "chunking_version": c.chunking_version,
              "token_count": c.token_count, "embedding_model": embedder.model_id} for c in batch],
        )
    return ChunkIndexManifest(next(iter(revs)), next(iter(pres)), next(iter(vers)), embedder.model_id, embedder.dim,
                              len(chunks), len({c.passage_id for c in chunks}), chunk_content_hash(chunks))

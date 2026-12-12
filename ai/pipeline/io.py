from __future__ import annotations

import json
from pathlib import Path

from ai.contracts import EvalQuery, PreparedPassage


def read_passages(path: str | Path) -> list[PreparedPassage]:
    return [PreparedPassage(**json.loads(l)) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def read_queries(path: str | Path) -> list[EvalQuery]:
    out = []
    for l in Path(path).read_text(encoding="utf-8").splitlines():
        if l.strip():
            d = json.loads(l); d["relevant_passage_ids"] = tuple(d["relevant_passage_ids"]); out.append(EvalQuery(**d))
    return out


def make_embedder(name: str):
    if name == "hashing":     # offline smoke tests ONLY; not a quality model
        from ai.embeddings.base import HashingEmbedder
        return HashingEmbedder(256)
    from ai.embeddings.base import SentenceTransformerEmbedder
    return SentenceTransformerEmbedder(name)

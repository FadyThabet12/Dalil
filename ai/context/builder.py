"""Context construction (Member 3): dedupe, budget, keep citation traceability."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from ai.contracts import RetrievedPassage
from ai.preprocessing.arabic import normalize_arabic


@dataclass(frozen=True)
class ContextConfig:
    max_passages: int = 5
    max_chars: int = 6000          # total budget for passage text
    max_chars_per_passage: int = 2000
    min_score: float | None = None


@dataclass
class ContextBundle:
    passages: tuple[RetrievedPassage, ...]
    dropped: dict[str, str] = field(default_factory=dict)  # passage_id -> reason


def build_context(retrieved: Sequence[RetrievedPassage], cfg: ContextConfig | None = None) -> ContextBundle:
    cfg = cfg or ContextConfig()
    kept: list[RetrievedPassage] = []
    dropped: dict[str, str] = {}
    seen_ids: set[str] = set()
    seen_text: set[str] = set()
    used = 0
    for p in sorted(retrieved, key=lambda p: p.rank):
        if p.passage_id in seen_ids:
            dropped[p.passage_id] = "duplicate_id"; continue
        key = normalize_arabic(p.text)
        if key in seen_text:
            dropped[p.passage_id] = "duplicate_text"; continue
        if cfg.min_score is not None and p.score < cfg.min_score:
            dropped[p.passage_id] = "low_score"; continue
        if len(kept) >= cfg.max_passages:
            dropped[p.passage_id] = "max_passages"; continue
        text = p.text[: cfg.max_chars_per_passage]
        if used + len(text) > cfg.max_chars:
            dropped[p.passage_id] = "char_budget"; continue
        used += len(text)
        seen_ids.add(p.passage_id); seen_text.add(key)
        kept.append(RetrievedPassage(p.passage_id, text, p.score, len(kept) + 1, p.title, p.metadata))
    return ContextBundle(tuple(kept), dropped)

"""Shared typed contracts between the four RAG components.

Only fields that actually exist in ArabicRAGB are required. Everything else is
optional and defaults to None / empty. Stdlib frozen dataclasses keep the AI
core dependency-free; the backend converts them to Pydantic schemas.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class PreparedPassage:
    """Member 1 -> Member 2. One unique passage of the fixed corpus."""
    passage_id: str
    original_text: str
    normalized_text: str
    title: str | None = None
    source_url: str | None = None
    source_category: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    dataset_revision: str = "UNPINNED"
    preprocessing_version: str = ""
    clean_text: str = ""   # markup-free text shown to users / the LLM; falls back to original_text when empty


@dataclass(frozen=True)
class PreparedChunk:
    """EXPERIMENT contract: one embedded unit of a parent passage. `passage_id` is ALWAYS the parent dataset id
    (evaluation ground truth and citations stay passage-level). Offsets index into the parent's clean_text, so
    `original_text` is reachable via passage_id and is deliberately not duplicated here."""
    chunk_id: str
    passage_id: str
    chunk_index: int
    total_chunks: int
    start_char: int
    end_char: int
    clean_text: str            # exact slice of the parent clean_text (display / LLM context)
    normalized_text: str       # what is embedded
    token_count: int           # tokens the embedder sees, INCLUDING special tokens
    chunking_version: str
    title: str | None = None
    source_url: str | None = None
    source_category: str | None = None
    dataset_revision: str = "UNPINNED"
    preprocessing_version: str = ""
    truncated: bool = False    # token_count > embedder max_seq_length
    forced_split: bool = False  # produced by clause/word-window fallback of an over-long sentence
    hard_split: bool = False    # a single word was cut (only for words longer than the token budget)


@dataclass(frozen=True)
class EvalQuery:
    """A benchmark query with its (single, synthetic) relevant passage(s)."""
    query_id: str
    query: str
    relevant_passage_ids: tuple[str, ...]
    split: str
    dialect: str | None = None
    complexity: str | None = None


@dataclass(frozen=True)
class RetrievedPassage:
    """Member 3 -> Member 4. A ranked retrieval hit (rank starts at 1)."""
    passage_id: str
    text: str
    score: float
    rank: int
    title: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GenerationRequest:
    question: str
    retrieved_context: tuple[RetrievedPassage, ...]
    prompt_version: str

    @property
    def actual_source_ids(self) -> tuple[str, ...]:
        return tuple(p.passage_id for p in self.retrieved_context)


@dataclass(frozen=True)
class GenerationResponse:
    answer: str
    cited_passage_ids: tuple[str, ...]
    insufficient_evidence: bool = False
    generation_metadata: Mapping[str, Any] = field(default_factory=dict)
    token_usage: Mapping[str, int] | None = None

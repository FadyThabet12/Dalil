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

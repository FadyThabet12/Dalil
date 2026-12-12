"""Turn ArabicRAGB records into unique prepared passages + evaluation queries.

The dataset stores one (query, passage) pair per record, so the same passage_id
can appear in many records. We deduplicate by passage_id, keep the FIRST text
seen, and report conflicts (same id, different text) instead of hiding them.
Relevance = the record's own passage_id (synthetic, per the card; there are no
human relevance judgments).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from ai.contracts import EvalQuery, PreparedPassage
from ai.dataset.schema import REQUIRED_FIELDS
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic


@dataclass
class PreparationResult:
    passages: list[PreparedPassage] = field(default_factory=list)
    queries: list[EvalQuery] = field(default_factory=list)
    skipped_invalid: int = 0
    records_seen: int = 0
    passage_text_conflicts: list[str] = field(default_factory=list)  # passage_ids


def _s(v: Any) -> str | None:
    return None if v is None or (isinstance(v, str) and not v.strip()) else str(v)


def prepare(
    records_by_split: Mapping[str, Iterable[Mapping[str, Any]]],
    dataset_revision: str,
    norm: NormalizationConfig | None = None,
    corpus_splits: tuple[str, ...] = ("train", "test"),
) -> PreparationResult:
    norm = norm or NormalizationConfig()
    version = norm.version()
    res = PreparationResult()
    by_id: dict[str, PreparedPassage] = {}

    for split, records in records_by_split.items():
        for rec in records:
            res.records_seen += 1
            if any(_s(rec.get(f)) is None for f in REQUIRED_FIELDS):
                res.skipped_invalid += 1
                continue
            pid = str(rec["passage_id"])
            text = str(rec["passage_text"])
            if split in corpus_splits:
                prev = by_id.get(pid)
                if prev is None:
                    by_id[pid] = PreparedPassage(
                        passage_id=pid,
                        original_text=text,
                        normalized_text=normalize_arabic(text, norm),
                        title=_s(rec.get("passage_title")),
                        source_url=_s(rec.get("source_url")),
                        source_category=_s(rec.get("source_category")),
                        metadata={},
                        dataset_revision=dataset_revision,
                        preprocessing_version=version,
                    )
                elif prev.original_text != text and pid not in res.passage_text_conflicts:
                    res.passage_text_conflicts.append(pid)
            res.queries.append(
                EvalQuery(
                    query_id=str(rec["id"]),
                    query=str(rec["query"]),
                    relevant_passage_ids=(pid,),
                    split=split,
                    dialect=_s(rec.get("query_dialect")),
                    complexity=_s(rec.get("query_complexity")),
                )
            )
    res.passages = list(by_id.values())
    return res

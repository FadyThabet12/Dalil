"""Turn ArabicRAGB records into unique prepared passages + evaluation queries.

One (query, passage) pair per record, so a passage_id can repeat: we deduplicate by passage_id, keep the FIRST text,
and report conflicts. Relevance = the record's own passage_id (synthetic; no human judgments).
Passages go through: clean_text (markup/noise) -> quality assessment -> normalised embedding text.
Only passages that are empty/too short are EXCLUDED from the index; everything else is merely flagged in the report.
Evaluation queries are never removed: queries whose gold passage was excluded are counted and reported."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Mapping

from ai.contracts import EvalQuery, PreparedPassage
from ai.dataset.schema import REQUIRED_FIELDS
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from ai.preprocessing.cleaning import CleaningConfig, QualityPolicy, assess_quality, clean_text, strip_for_embedding


@dataclass
class PreparationResult:
    passages: list[PreparedPassage] = field(default_factory=list)
    queries: list[EvalQuery] = field(default_factory=list)
    skipped_invalid: int = 0
    records_seen: int = 0
    passage_text_conflicts: list[str] = field(default_factory=list)
    excluded: dict[str, list[str]] = field(default_factory=dict)       # passage_id -> reasons (NOT indexed)
    flagged: dict[str, int] = field(default_factory=dict)              # issue -> number of passages
    cleaning_ops: dict[str, int] = field(default_factory=dict)         # op -> number of passages changed
    duplicate_text_groups: int = 0                                     # different ids, identical normalised text
    queries_with_excluded_gold: int = 0


def _s(v: Any) -> str | None:
    return None if v is None or (isinstance(v, str) and not v.strip()) else str(v)


def preprocessing_version(norm: NormalizationConfig, clean: CleaningConfig) -> str:
    blob = json.dumps({"norm": asdict(norm), "clean": asdict(clean)}, sort_keys=True).encode()
    return "prep-" + hashlib.sha256(blob).hexdigest()[:10]


def prepare(
    records_by_split: Mapping[str, Iterable[Mapping[str, Any]]],
    dataset_revision: str,
    norm: NormalizationConfig | None = None,
    corpus_splits: tuple[str, ...] = ("train", "test"),
    cleaning: CleaningConfig | None = None,
    quality: QualityPolicy | None = None,
) -> PreparationResult:
    norm, cleaning = norm or NormalizationConfig(), cleaning or CleaningConfig()
    quality = quality or QualityPolicy(min_chars=1, min_tokens=1)      # library default: drop only empty passages
    version = preprocessing_version(norm, cleaning)
    res = PreparationResult()
    by_id: dict[str, PreparedPassage] = {}
    raw_by_id: dict[str, str] = {}

    for split, records in records_by_split.items():
        for rec in records:
            res.records_seen += 1
            if any(_s(rec.get(f)) is None for f in REQUIRED_FIELDS):
                res.skipped_invalid += 1
                continue
            pid, text = str(rec["passage_id"]), str(rec["passage_text"])
            if split in corpus_splits:
                if pid in raw_by_id:
                    if raw_by_id[pid] != text and pid not in res.passage_text_conflicts:
                        res.passage_text_conflicts.append(pid)
                else:
                    raw_by_id[pid] = text
                    cr = clean_text(text, cleaning)
                    for op in cr.ops:
                        res.cleaning_ops[op] = res.cleaning_ops.get(op, 0) + 1
                    issues = assess_quality(cr.text, quality)
                    for i in issues:
                        res.flagged[i] = res.flagged.get(i, 0) + 1
                    drop = [i for i in issues if i in quality.drop_reasons]
                    if drop:
                        res.excluded[pid] = drop
                    else:
                        by_id[pid] = PreparedPassage(
                            passage_id=pid, original_text=text, clean_text=cr.text,
                            normalized_text=normalize_arabic(strip_for_embedding(cr.text), norm),
                            title=_s(rec.get("passage_title")), source_url=_s(rec.get("source_url")),
                            source_category=_s(rec.get("source_category")), metadata={},
                            dataset_revision=dataset_revision, preprocessing_version=version)
            res.queries.append(EvalQuery(
                query_id=str(rec["id"]), query=str(rec["query"]), relevant_passage_ids=(pid,), split=split,
                dialect=_s(rec.get("query_dialect")), complexity=_s(rec.get("query_complexity"))))
    res.passages = list(by_id.values())
    res.queries_with_excluded_gold = sum(1 for q in res.queries if q.relevant_passage_ids[0] in res.excluded)
    groups = Counter(p.normalized_text for p in res.passages)
    res.duplicate_text_groups = sum(1 for c in groups.values() if c > 1)
    return res

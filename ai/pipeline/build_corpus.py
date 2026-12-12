"""Offline pipeline step: raw records -> validated, prepared corpus + quality report.
All statistics are COMPUTED from the data passed in; nothing is hard-coded."""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping

from ai.dataset.prepare import prepare
from ai.dataset.schema import validate_records
from ai.preprocessing.arabic import NormalizationConfig


def build_corpus(records_by_split: Mapping[str, list[Mapping[str, Any]]], dataset_revision: str,
                 out_dir: str | Path, norm: NormalizationConfig | None = None) -> dict:
    norm = norm or NormalizationConfig()
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    validation = {s: validate_records(r) for s, r in records_by_split.items()}
    res = prepare(records_by_split, dataset_revision, norm)

    with (out / "passages.jsonl").open("w", encoding="utf-8") as f:
        for p in res.passages:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
    with (out / "queries.jsonl").open("w", encoding="utf-8") as f:
        for q in res.queries:
            f.write(json.dumps(asdict(q), ensure_ascii=False) + "\n")

    lens = sorted(len(p.original_text) for p in res.passages)
    report = {
        "dataset_revision": dataset_revision,
        "preprocessing_version": norm.version(),
        "preprocessing_config": asdict(norm),
        "records_per_split": {s: len(r) for s, r in records_by_split.items()},
        "validation": {s: {"total": v.total, "valid": v.valid, "issues": v.issues,
                           "examples": v.examples} for s, v in validation.items()},
        "unique_passages": len(res.passages),
        "queries": len(res.queries),
        "skipped_invalid_records": res.skipped_invalid,
        "passage_text_conflicts": res.passage_text_conflicts,
        "passage_chars": {"min": lens[0], "median": lens[len(lens) // 2], "max": lens[-1]} if lens else {},
        "dialect_counts": dict(Counter(q.dialect for q in res.queries)),
        "complexity_counts": dict(Counter(q.complexity for q in res.queries)),
        "category_counts": dict(Counter(p.source_category for p in res.passages)),
    }
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report

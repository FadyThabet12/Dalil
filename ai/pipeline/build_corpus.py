"""Offline pipeline step: raw records -> validated, cleaned, prepared corpus + quality report.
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
from ai.preprocessing.cleaning import CleaningConfig, QualityPolicy

PRODUCTION_QUALITY = QualityPolicy(min_chars=10, min_tokens=3)


def build_corpus(records_by_split: Mapping[str, list[Mapping[str, Any]]], dataset_revision: str,
                 out_dir: str | Path, norm: NormalizationConfig | None = None,
                 cleaning: CleaningConfig | None = None, quality: QualityPolicy | None = None) -> dict:
    norm, cleaning, quality = norm or NormalizationConfig(), cleaning or CleaningConfig(), quality or PRODUCTION_QUALITY
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    validation = {s: validate_records(r) for s, r in records_by_split.items()}
    res = prepare(records_by_split, dataset_revision, norm, cleaning=cleaning, quality=quality)

    with (out / "passages.jsonl").open("w", encoding="utf-8") as f:
        for p in res.passages:
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
    with (out / "queries.jsonl").open("w", encoding="utf-8") as f:
        for q in res.queries:
            f.write(json.dumps(asdict(q), ensure_ascii=False) + "\n")
    with (out / "excluded.jsonl").open("w", encoding="utf-8") as f:       # auditable: what was left out and why
        for pid, reasons in res.excluded.items():
            f.write(json.dumps({"passage_id": pid, "reasons": reasons}, ensure_ascii=False) + "\n")

    lens = sorted(len(p.clean_text) for p in res.passages)
    total = len(res.passages) + len(res.excluded)
    report = {
        "dataset_revision": dataset_revision,
        "preprocessing_version": res.passages[0].preprocessing_version if res.passages else None,
        "normalization_config": asdict(norm), "cleaning_config": asdict(cleaning), "quality_policy": asdict(quality),
        "records_per_split": {s: len(r) for s, r in records_by_split.items()},
        "validation": {s: {"total": v.total, "valid": v.valid, "issues": v.issues, "examples": v.examples}
                       for s, v in validation.items()},
        "unique_passages_seen": total, "indexed_passages": len(res.passages),
        "excluded_passages": len(res.excluded), "excluded_fraction": (len(res.excluded) / total) if total else 0.0,
        "flagged_passages": res.flagged, "cleaning_ops_applied": res.cleaning_ops,
        "duplicate_text_groups": res.duplicate_text_groups,
        "queries": len(res.queries), "queries_with_excluded_gold": res.queries_with_excluded_gold,
        "skipped_invalid_records": res.skipped_invalid,
        "passage_text_conflicts": res.passage_text_conflicts,
        "passage_chars": {"min": lens[0], "median": lens[len(lens) // 2], "max": lens[-1]} if lens else {},
        "dialect_counts": dict(Counter(q.dialect for q in res.queries)),
        "complexity_counts": dict(Counter(q.complexity for q in res.queries)),
        "category_counts": dict(Counter(p.source_category for p in res.passages)),
    }
    # kept for older consumers/tests
    report["unique_passages"] = len(res.passages)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report

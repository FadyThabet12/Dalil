"""Data-validation gate for the corpus build (fail the pipeline instead of indexing bad data)."""
from __future__ import annotations


def check_corpus(report: dict, max_excluded_fraction: float = 0.02, max_conflict_fraction: float = 0.01,
                 max_invalid_fraction: float = 0.01, min_passages: int = 1) -> list[str]:
    """Return a list of problems (empty == OK). Thresholds are policy: tune them from the first real report."""
    problems = []
    seen = report.get("unique_passages_seen", 0)
    if report.get("indexed_passages", 0) < min_passages:
        problems.append("no passages would be indexed")
    if report.get("excluded_fraction", 0.0) > max_excluded_fraction:
        problems.append(f"excluded fraction {report['excluded_fraction']:.3f} > {max_excluded_fraction}")
    if seen and len(report.get("passage_text_conflicts", [])) / seen > max_conflict_fraction:
        problems.append("too many passage_ids with conflicting texts")
    records = sum(report.get("records_per_split", {}).values())
    if records and report.get("skipped_invalid_records", 0) / records > max_invalid_fraction:
        problems.append("too many invalid records")
    return problems

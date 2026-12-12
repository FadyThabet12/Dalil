"""ArabicRAGB schema, taken from the dataset card (not guessed).

Record fields per the card: id, query, query_dialect, query_complexity,
passage_id, passage_title, passage_text, source_url, source_category.
Splits per the card: train (10,530) and test (2,633). No dev split exists.

The card is internally inconsistent about the multi-hop label ("multi_hop" in
the field table, "Multi-hop" in the stats table), so complexity values are NOT
hard-validated; scripts/inspect_dataset.py reports what is actually observed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

REQUIRED_FIELDS = ("id", "query", "passage_id", "passage_text")
OPTIONAL_FIELDS = (
    "query_dialect", "query_complexity", "passage_title", "source_url", "source_category",
)
KNOWN_SPLITS = ("train", "test")


@dataclass
class ValidationReport:
    total: int = 0
    valid: int = 0
    issues: dict[str, int] = field(default_factory=dict)
    examples: dict[str, list[str]] = field(default_factory=dict)  # issue -> record ids

    def add(self, issue: str, record_id: str) -> None:
        self.issues[issue] = self.issues.get(issue, 0) + 1
        bucket = self.examples.setdefault(issue, [])
        if len(bucket) < 5:
            bucket.append(record_id)


def _blank(v: Any) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def validate_records(records: Iterable[Mapping[str, Any]]) -> ValidationReport:
    """Check required fields, blanks and duplicate record ids. Never mutates."""
    rep = ValidationReport()
    seen: set[str] = set()
    for rec in records:
        rep.total += 1
        rid = str(rec.get("id", f"<row {rep.total}>"))
        ok = True
        for f in REQUIRED_FIELDS:
            if f not in rec:
                rep.add(f"missing_field:{f}", rid)
                ok = False
            elif _blank(rec[f]):
                rep.add(f"blank_field:{f}", rid)
                ok = False
        if rid in seen:
            rep.add("duplicate_record_id", rid)
            ok = False
        seen.add(rid)
        if ok:
            rep.valid += 1
    return rep

"""Read-only profile of the raw dataset: sizes, overlap between splits, conflicts, length, noise rates, samples.
Used BEFORE indexing to decide whether the cleaning rules fit the real data. Nothing here modifies anything."""
from __future__ import annotations

import hashlib
import re
import statistics
from collections import Counter
from typing import Any, Iterable, Mapping

from ai.pipeline.encoding import looks_like_mojibake
from ai.preprocessing.cleaning import CleaningConfig, QualityPolicy, arabic_ratio, assess_quality, clean_text

_NOISE = {
    "pipe_table_residue": re.compile(r"\|"),
    "wikidata_mentions": re.compile("ويكي ?بيانات|wikidata", re.I),
    "wiki_markup": re.compile(r"\[\[|\{\{|^=+.*=+$", re.M),
    "html_tags_or_entities": re.compile(r"</?[a-zA-Z][^>]*>|&[a-z]{2,6};"),
    "urls": re.compile(r"https?://|www\."),
    "reference_markers": re.compile(r"\[\s*[0-9\u0660-\u0669]{1,3}\s*\]"),
}


def profile(records_by_split: Mapping[str, Iterable[Mapping[str, Any]]], n_samples: int = 5,
            quality: QualityPolicy | None = None) -> dict:
    quality = quality or QualityPolicy(min_chars=10, min_tokens=3)
    ids_by_split: dict[str, set[str]] = {}
    qpp: dict[str, Counter] = {}
    texts: dict[str, set[str]] = {}
    first: dict[str, Mapping[str, Any]] = {}
    for split, recs in records_by_split.items():
        ids, c = set(), Counter()
        for r in recs:
            pid = str(r["passage_id"])
            ids.add(pid); c[pid] += 1
            texts.setdefault(pid, set()).add(str(r["passage_text"]))
            first.setdefault(pid, r)
        ids_by_split[split], qpp[split] = ids, c
    splits = {}
    for s, ids in ids_by_split.items():
        v = sorted(qpp[s].values())
        splits[s] = {"rows": sum(qpp[s].values()), "unique_passages": len(ids),
                     "queries_per_passage": {"min": v[0], "median": statistics.median(v), "max": v[-1]} if v else {}}
    names = sorted(ids_by_split)
    union = set().union(*ids_by_split.values()) if ids_by_split else set()
    overlap = {}
    if len(names) == 2:
        a, b = (ids_by_split[n] for n in names)
        overlap = {"shared_by_both_splits": len(a & b), f"only_in_{names[0]}": len(a - b), f"only_in_{names[1]}": len(b - a)}
    raw = {pid: next(iter(sorted(t))) for pid, t in texts.items()}
    lens = sorted(len(t) for t in raw.values())
    noise = {k: sum(bool(rx.search(t)) for t in raw.values()) / len(raw) for k, rx in _NOISE.items()} if raw else {}
    noise["mojibake"] = sum(looks_like_mojibake(t) for t in raw.values()) / len(raw) if raw else 0.0
    noise["low_arabic_ratio"] = sum(arabic_ratio(t) < 0.5 for t in raw.values()) / len(raw) if raw else 0.0
    cfg, dropped, flagged, ops, changed = CleaningConfig(), Counter(), Counter(), Counter(), 0
    for t in raw.values():
        cr = clean_text(t, cfg)
        ops.update(cr.ops); changed += bool(cr.ops)
        issues = assess_quality(cr.text, quality)
        flagged.update(issues); dropped.update(i for i in issues if i in quality.drop_reasons)
    pick = sorted(raw, key=lambda p: hashlib.sha256(p.encode()).hexdigest())[:n_samples]
    return {
        "splits": splits, "unique_passages_total": len(union), "split_overlap": overlap,
        "passage_ids_with_conflicting_texts": sum(len(t) > 1 for t in texts.values()),
        "chars": {"min": lens[0], "median": lens[len(lens) // 2], "p90": lens[int(0.9 * (len(lens) - 1))], "max": lens[-1],
                  "under_50": sum(x < 50 for x in lens), "over_3000": sum(x > 3000 for x in lens)} if lens else {},
        "noise_rate_in_raw_passages": {k: round(v, 4) for k, v in noise.items()},
        "cleaning_preview": {"passages_changed_by_cleaning": changed, "ops": dict(ops), "flagged": dict(flagged),
                             "would_be_excluded": dict(dropped)},
        "samples": [{"passage_id": p, "title": first[p].get("passage_title"), "category": first[p].get("source_category"),
                     "chars": len(raw[p]), "text_start": raw[p][:300]} for p in pick],
    }

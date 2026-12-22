"""Dataset quality statistics computation.

Mario — Dataset Engineering & Arabic Preprocessing (Project 7, RAG).

Produces a JSON statistics report covering:
- volume (passage count, splits)
- completeness (missing values per field)
- uniqueness (duplicated ids / duplicated text)
- Arabic text quality (length stats, non-Arabic script ratio, tatweel/diacritics presence)
- dialect/orthography hints (alef variants, alif maqsura)
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Iterable

from .config import PROCESSED_DIR, STATISTICS_JSON

# Arabic script range (basic Arabic block + Arabic supplement)
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
_ALEF_VARIANTS_RE = re.compile(r"[إأآٱ]")
_ALIF_MAXSURA_RE = re.compile(r"ى")
_TATWEEL_RE = re.compile(r"\u0640")
_DIACRITICS_RE = re.compile(r"[\u064B-\u0652\u0670]")


def _arabic_char_ratio(text: str) -> float:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    arabic = sum(1 for ch in letters if _ARABIC_RE.search(ch))
    return arabic / len(letters)


def _has_tatweel(text: str) -> bool:
    return bool(_TATWEEL_RE.search(text))


def _has_diacritics(text: str) -> bool:
    return bool(_DIACRITICS_RE.search(text))


def _has_alef_variants(text: str) -> bool:
    return bool(_ALEF_VARIANTS_RE.search(text))


def _has_alif_maxsura(text: str) -> bool:
    return bool(_ALIF_MAXSURA_RE.search(text))


def compute_statistics(passages: list[dict], preprocessed: list[dict] | None = None) -> dict:
    """Compute quality statistics for a list of passages.

    Parameters
    ----------
    passages : list[dict]
        Raw unified passages (from data_loading).
    preprocessed : list[dict] | None
        Optional preprocessed passage dicts (from arabic_preprocessing).
        If given, text-quality metrics use the normalized text.

    Returns
    -------
    dict : statistics report
    """
    n = len(passages)

    # --- Volume ---
    split_counter = Counter(p.get("split", "unknown") for p in passages)
    source_counter = Counter(p.get("source", "unknown") for p in passages)
    domain_counter = Counter(p.get("domain") or "unspecified" for p in passages)

    # --- Completeness ---
    missing_id = sum(1 for p in passages if not p.get("id"))
    missing_text = sum(1 for p in passages if not p.get("text"))
    missing_title = sum(1 for p in passages if not p.get("title"))
    empty_text = sum(1 for p in passages if not (p.get("text") or "").strip())

    # --- Uniqueness ---
    ids = [p.get("id") for p in passages]
    id_counter = Counter(ids)
    duplicate_ids = sum(1 for c in id_counter.values() if c > 1)
    duplicate_id_groups = sum(1 for c in id_counter.values() if c > 1 for _ in [c])
    # unique ids that occur more than once
    dup_id_keys = [k for k, c in id_counter.items() if c > 1]

    texts = [(p.get("text") or "").strip() for p in passages]
    text_counter = Counter(texts)
    duplicate_texts = sum(1 for c in text_counter.values() if c > 1)
    unique_texts = len(text_counter)

    # --- Text quality ---
    char_lengths = [len(p.get("text") or "") for p in passages]
    word_lengths = [len((p.get("text") or "").split()) for p in passages]

    def _stats(vals):
        if not vals:
            return {"min": 0, "max": 0, "mean": 0.0, "median": 0.0}
        s = sorted(vals)
        mean = sum(s) / len(s)
        median = s[len(s) // 2]
        return {"min": min(s), "max": max(s), "mean": round(mean, 2), "median": median}

    # Arabic character ratio (prefer normalized text if available)
    source_of_text = preprocessed if preprocessed else passages
    text_field = "normalized_text" if preprocessed else "text"
    arabic_ratios = []
    tatweel_count = 0
    diacritics_count = 0
    alef_variants_count = 0
    alif_maxsura_count = 0
    non_arabic_script_count = 0

    for p in source_of_text:
        t = p.get(text_field, "") if isinstance(p, dict) else getattr(p, text_field, "")
        t = t or ""
        arabic_ratios.append(_arabic_char_ratio(t))
        if _has_tatweel(t):
            tatweel_count += 1
        if _has_diacritics(t):
            diacritics_count += 1
        if _has_alef_variants(t):
            alef_variants_count += 1
        if _has_alif_maxsura(t):
            alif_maxsura_count += 1
        if _arabic_char_ratio(t) < 0.5 and len(t.strip()) > 0:
            non_arabic_script_count += 1

    mean_arabic_ratio = round(sum(arabic_ratios) / len(arabic_ratios), 4) if arabic_ratios else 0.0

    # Preprocessing effect (delta) when preprocessed provided
    preprocessing_delta = None
    if preprocessed:
        orig_words = [p.get("word_count_original", 0) for p in preprocessed]
        clean_words = [p.get("word_count_cleaned", 0) for p in preprocessed]
        preprocessing_delta = {
            "mean_original_word_count": round(sum(orig_words) / len(orig_words), 2) if orig_words else 0,
            "mean_cleaned_word_count": round(sum(clean_words) / len(clean_words), 2) if clean_words else 0,
            "empty_after_cleaning": sum(1 for p in preprocessed if p.get("is_empty")),
        }

    stats = {
        "dataset": {
            "name": "ArabicRAGB",
            "total_passages": n,
            "splits": dict(split_counter),
            "sources": dict(source_counter),
            "domains": dict(domain_counter),
        },
        "completeness": {
            "missing_id": missing_id,
            "missing_text": missing_text,
            "missing_title": missing_title,
            "empty_text": empty_text,
            "completeness_rate_text": round((n - missing_text) / n, 4) if n else 0.0,
        },
        "uniqueness": {
            "duplicate_ids": duplicate_ids,
            "duplicate_id_keys": dup_id_keys[:20],
            "duplicate_texts": duplicate_texts,
            "unique_texts": unique_texts,
            "duplicate_rate": round(duplicate_texts / n, 4) if n else 0.0,
        },
        "text_length": {
            "characters": _stats(char_lengths),
            "words": _stats(word_lengths),
        },
        "arabic_quality": {
            "mean_arabic_char_ratio": mean_arabic_ratio,
            "passages_with_tatweel": tatweel_count,
            "passages_with_diacritics": diacritics_count,
            "passages_with_alef_variants": alef_variants_count,
            "passages_with_alif_maxsura": alif_maxsura_count,
            "passages_low_arabic_script": non_arabic_script_count,
        },
        "preprocessing": preprocessing_delta,
    }
    return stats


def save_statistics(stats: dict, path: str | Path | None = None) -> Path:
    """Save statistics dict to JSON. Returns the written path."""
    path = Path(path or PROCESSED_DIR / STATISTICS_JSON)
    path.parent.mkdir(parents=True, exist_ok=True)
    import json
    with open(path, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    return path


if __name__ == "__main__":  # pragma: no cover
    import json
    from data_loading import load_arabicragb
    from arabic_preprocessing import preprocess_batch

    result = load_arabicragb()
    passages = result["passages"]
    preprocessed = [p.to_dict() for p in preprocess_batch(passages)]
    stats = compute_statistics(passages, preprocessed)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    out = save_statistics(stats)
    print("saved statistics to", out)

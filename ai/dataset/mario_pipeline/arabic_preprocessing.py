"""Arabic text preprocessing for ArabicRAGB."""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict, field
from typing import Optional

from .config import (
    NORMALIZE_ALEF,
    NORMALIZE_YA,
    REMOVE_TATWEEL,
    NORMALIZE_DIACRITICS,
    CLEAN_WHITESPACE,
    PRESERVE_ORIGINAL,
)

_ALEF_VARIANTS = re.compile(r"[إأآٱ]")
_TATWEEL = re.compile(r"\u0640")
_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670]")
_BIDI = re.compile(r"[\u200E\u200F\u200C\u200D]")
_WS = re.compile(r"\s+")
_YA_ALIF_MAXSURA = re.compile(r"ى")


@dataclass
class PreprocessedPassage:
    passage_id: str
    original_text: str
    cleaned_text: str
    normalized_text: str
    language: str = "ar"
    domain: Optional[str] = None
    source: Optional[str] = None
    title: Optional[str] = None
    char_count_original: int = 0
    char_count_cleaned: int = 0
    char_count_normalized: int = 0
    word_count_original: int = 0
    word_count_cleaned: int = 0
    word_count_normalized: int = 0
    steps_applied: list[str] = field(default_factory=list)
    is_empty: bool = False
    is_duplicate: bool = False
    source_url: Optional[str] = None
    source_category: Optional[str] = None
    splits: list[str] = field(default_factory=list)
    query_record_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def normalize_alef(text: str) -> str:
    return _ALEF_VARIANTS.sub("ا", text)


def normalize_ya(text: str) -> str:
    return _YA_ALIF_MAXSURA.sub("ي", text)


def remove_tatweel(text: str) -> str:
    return _TATWEEL.sub("", text)


def normalize_diacritics(text: str) -> str:
    return _DIACRITICS.sub("", text)


def remove_bidi_marks(text: str) -> str:
    return _BIDI.sub("", text)


def clean_whitespace(text: str) -> str:
    return _WS.sub(" ", text).strip()


def _as_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def preprocess_text(
    text: str,
    do_alef: bool = NORMALIZE_ALEF,
    do_ya: bool = NORMALIZE_YA,
    do_tatweel: bool = REMOVE_TATWEEL,
    do_diacritics: bool = NORMALIZE_DIACRITICS,
    do_whitespace: bool = CLEAN_WHITESPACE,
    do_bidi: bool = True,
) -> str:
    """Apply configured normalization steps to a string."""

    out = _as_text(text)

    if do_bidi:
        out = remove_bidi_marks(out)

    if do_whitespace:
        out = clean_whitespace(out)

    if do_tatweel:
        out = remove_tatweel(out)

    if do_alef:
        out = normalize_alef(out)

    if do_ya:
        out = normalize_ya(out)

    if do_diacritics:
        out = normalize_diacritics(out)

    if do_whitespace:
        out = clean_whitespace(out)

    return out


def preprocess_passage(
    passage: dict,
    text_key: str = "text",
    id_key: str = "id",
    normalize_diacritics: bool = NORMALIZE_DIACRITICS,
    preserve_original: bool = PRESERVE_ORIGINAL,
) -> PreprocessedPassage:
    """Preprocess one passage while preserving its metadata."""

    raw_text = _as_text(passage.get(text_key))
    original_text = raw_text if preserve_original else ""

    cleaned = raw_text
    steps = []

    cleaned = remove_bidi_marks(cleaned)
    steps.append("remove_bidi_marks")

    if CLEAN_WHITESPACE:
        cleaned = clean_whitespace(cleaned)
        steps.append("clean_whitespace")

    if REMOVE_TATWEEL:
        cleaned = remove_tatweel(cleaned)
        steps.append("remove_tatweel")

    normalized = cleaned

    if NORMALIZE_ALEF:
        normalized = normalize_alef(normalized)
        steps.append("normalize_alef")

    if NORMALIZE_YA:
        normalized = normalize_ya(normalized)
        steps.append("normalize_ya")

    if normalize_diacritics:
        normalized = globals()["normalize_diacritics"](normalized)
        steps.append("normalize_diacritics")

    if CLEAN_WHITESPACE:
        normalized = clean_whitespace(normalized)
        if normalized != cleaned:
            steps.append("clean_whitespace_final")

    def char_count(value: str) -> int:
        return len(value)

    def word_count(value: str) -> int:
        return len(value.split())

    return PreprocessedPassage(
        passage_id=str(
            passage.get(id_key)
            or passage.get("passage_id")
            or ""
        ),
        original_text=original_text,
        cleaned_text=cleaned,
        normalized_text=normalized,
        language=passage.get("language") or "ar",
        domain=passage.get("source_category") or passage.get("domain"),
        source=passage.get("source_url") or passage.get("source"),
        title=passage.get("title"),
        char_count_original=char_count(original_text),
        char_count_cleaned=char_count(cleaned),
        char_count_normalized=char_count(normalized),
        word_count_original=word_count(original_text),
        word_count_cleaned=word_count(cleaned),
        word_count_normalized=word_count(normalized),
        steps_applied=steps,
        is_empty=not bool(normalized.strip()),
        source_url=passage.get("source_url"),
        source_category=passage.get("source_category"),
        splits=list(passage.get("splits") or []),
        query_record_ids=list(passage.get("query_record_ids") or []),
    )


def preprocess_batch(
    passages: list[dict],
    text_key: str = "text",
    id_key: str = "id",
    normalize_diacritics: bool = NORMALIZE_DIACRITICS,
    preserve_original: bool = PRESERVE_ORIGINAL,
) -> list[PreprocessedPassage]:
    """Preprocess a batch of passages."""

    return [
        preprocess_passage(
            passage,
            text_key=text_key,
            id_key=id_key,
            normalize_diacritics=normalize_diacritics,
            preserve_original=preserve_original,
        )
        for passage in passages
    ]


if __name__ == "__main__":
    demo = "أُحِبُّ اللُّغَةَ العربيّة ـ ى"
    result = preprocess_passage({
        "id": "demo_1",
        "text": demo,
        "title": "demo",
    })
    print(result.to_dict())

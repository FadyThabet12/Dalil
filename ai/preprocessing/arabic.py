"""Configurable, non-destructive Arabic normalisation.

Normalised text is used ONLY for embedding/matching. The original text is
always preserved separately. Dialectal Arabic is never rewritten to MSA:
only orthographic variants are unified.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass

_TATWEEL = "\u0640"
_DIACRITICS = re.compile("[\u064B-\u0652\u0670]")  # fathatan..sukun + dagger alef
_ALEF_VARIANTS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
_YA_MAP = str.maketrans({"ى": "ي"})
_TA_MARBUTA = str.maketrans({"ة": "ه"})
_ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_WS = re.compile(r"\s+")
_REPEATS = re.compile("([\u0621-\u064A])\\1{2,}")


@dataclass(frozen=True)
class NormalizationConfig:
    unicode_nfkc: bool = True
    normalize_alef: bool = True
    normalize_ya: bool = True          # alef maqsura -> ya
    normalize_ta_marbuta: bool = False  # lossy; off by default
    remove_tatweel: bool = True
    remove_diacritics: bool = True
    normalize_digits: bool = True       # Arabic-Indic -> ASCII
    collapse_repeated_letters: bool = True  # ههههه -> هه (Arabic letters only; Arabic never triples a letter)
    collapse_whitespace: bool = True

    def version(self) -> str:
        """Stable short hash of the config, recorded in every prepared passage."""
        blob = json.dumps(asdict(self), sort_keys=True).encode()
        return "arnorm-" + hashlib.sha256(blob).hexdigest()[:10]


def normalize_arabic(text: str, config: NormalizationConfig | None = None) -> str:
    cfg = config or NormalizationConfig()
    if cfg.unicode_nfkc:
        text = unicodedata.normalize("NFKC", text)
    if cfg.remove_tatweel:
        text = text.replace(_TATWEEL, "")
    if cfg.remove_diacritics:
        text = _DIACRITICS.sub("", text)
    if cfg.normalize_alef:
        text = text.translate(_ALEF_VARIANTS)
    if cfg.normalize_ya:
        text = text.translate(_YA_MAP)
    if cfg.normalize_ta_marbuta:
        text = text.translate(_TA_MARBUTA)
    if cfg.normalize_digits:
        text = text.translate(_ARABIC_INDIC)
    if cfg.collapse_repeated_letters:
        text = _REPEATS.sub(r"\1\1", text)
    if cfg.collapse_whitespace:
        text = _WS.sub(" ", text).strip()
    return text

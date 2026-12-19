"""Corpus cleaning: strip markup/noise from passages BEFORE Arabic normalisation.

Three text versions exist per passage:
  original_text : exactly as in the dataset (never modified)
  clean_text    : markup/noise removed, diacritics/dialect words untouched -> shown to the LLM and the user
  normalized_text: clean_text + URLs/emails removed + Arabic normalisation -> embedded and indexed
Everything is configurable, versioned (hash recorded in every passage) and reports what it changed."""
from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import asdict, dataclass, field

from ai.pipeline.encoding import looks_like_mojibake, try_repair

_FLAGS = re.IGNORECASE | re.DOTALL
_HTML_BLOCK = re.compile(r"<(script|style|ref)[^>]*>.*?</\1\s*>|<!--.*?-->", _FLAGS)
_HTML_TAG = re.compile(r"</?[a-zA-Z][^>\n]{0,200}>")
_WIKI_TEMPLATE = re.compile(r"\{\{[^{}]*\}\}")
_WIKI_TABLE = re.compile(r"\{\|.*?\|\}", _FLAGS)
_WIKI_MEDIA = re.compile(r"\[\[\s*(?:file|image|category|ملف|صورة|تصنيف)\s*:[^\]]*\]\]", _FLAGS)
_WIKI_LINK_LABEL = re.compile(r"\[\[[^\[\]|]*\|([^\[\]]*)\]\]")
_WIKI_LINK = re.compile(r"\[\[([^\[\]|]*)\]\]")
_WIKI_EXT_LINK = re.compile(r"\[(?:https?://|www\.)\S+\s+([^\]]+)\]")
_WIKI_HEADING = re.compile(r"^\s*=+\s*(.*?)\s*=+\s*$", re.MULTILINE)
_WIKI_QUOTES = re.compile(r"'{2,}")
_REF_NUM = re.compile(r"\[\s*[0-9\u0660-\u0669]{1,3}\s*\]")
_REF_TEXT = re.compile(r"\[\s*(?:citation needed|بحاجة لمصدر|مطلوب مصدر|مصدر\s*\?)\s*\]", _FLAGS)
_CONTROL = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\u00ad\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f]")
_MULTI_PUNCT = re.compile(r"([!؟?])\1+")
_DOTS = re.compile(r"\.{4,}")
_SPACES = re.compile(r"[ \t\u00a0]+")
_NEWLINES = re.compile(r"\n{3,}")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_ARABIC_LETTER = re.compile("[\u0621-\u064A\u0671-\u06D3]")


@dataclass(frozen=True)
class CleaningConfig:
    strip_html: bool = True
    strip_wiki_markup: bool = True
    strip_reference_markers: bool = True
    remove_control_chars: bool = True
    repair_mojibake: bool = True
    collapse_repeated_punct: bool = True
    collapse_whitespace: bool = True

    def version(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:10]


@dataclass(frozen=True)
class QualityPolicy:
    """What to EXCLUDE from the index (everything else is only flagged in the report)."""
    min_chars: int = 10
    min_tokens: int = 3
    min_arabic_ratio: float = 0.5     # flag only: the dataset is Arabic-only, so a low ratio is suspicious, not fatal
    drop_reasons: tuple[str, ...] = ("empty", "too_short", "few_tokens")


@dataclass
class CleanResult:
    text: str
    ops: list[str] = field(default_factory=list)


def clean_text(text: str, cfg: CleaningConfig | None = None) -> CleanResult:
    cfg = cfg or CleaningConfig()
    ops: list[str] = []

    def step(name: str, fn) -> None:
        nonlocal text
        new = fn(text)
        if new != text:
            ops.append(name); text = new

    if cfg.repair_mojibake and looks_like_mojibake(text):
        step("repair_mojibake", lambda t: try_repair(t) or t)
    if cfg.remove_control_chars:
        step("remove_control_chars", lambda t: _CONTROL.sub("", t))
    if cfg.strip_html:
        step("strip_html", lambda t: html.unescape(_HTML_TAG.sub(" ", _HTML_BLOCK.sub(" ", t))))
    if cfg.strip_wiki_markup:
        def wiki(t: str) -> str:
            t = _WIKI_TABLE.sub(" ", t)
            for _ in range(3):                      # nested templates
                t = _WIKI_TEMPLATE.sub(" ", t)
            t = _WIKI_MEDIA.sub(" ", t)
            t = _WIKI_LINK_LABEL.sub(r"\1", t)
            t = _WIKI_LINK.sub(r"\1", t)
            t = _WIKI_EXT_LINK.sub(r"\1", t)
            t = _WIKI_HEADING.sub(r"\1", t)
            return _WIKI_QUOTES.sub("", t)
        step("strip_wiki_markup", wiki)
    if cfg.strip_reference_markers:
        step("strip_reference_markers", lambda t: _REF_TEXT.sub("", _REF_NUM.sub("", t)))
    if cfg.collapse_repeated_punct:
        step("collapse_repeated_punct", lambda t: _DOTS.sub("...", _MULTI_PUNCT.sub(r"\1", t)))
    if cfg.collapse_whitespace:
        step("collapse_whitespace", lambda t: _NEWLINES.sub("\n\n", _SPACES.sub(" ", t)).replace(" \n", "\n").strip())
    return CleanResult(text, ops)


def strip_for_embedding(text: str) -> str:
    """URLs and emails carry no semantics for the embedder. Applied to the EMBEDDED text only."""
    return _SPACES.sub(" ", _EMAIL.sub(" ", _URL.sub(" ", text))).strip()


def arabic_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return (len(_ARABIC_LETTER.findall(text)) / len(letters)) if letters else 0.0


def assess_quality(clean: str, policy: QualityPolicy | None = None) -> list[str]:
    p = policy or QualityPolicy()
    issues = []
    if not clean.strip():
        return ["empty"]
    if len(clean) < p.min_chars:
        issues.append("too_short")
    if len(clean.split()) < p.min_tokens:
        issues.append("few_tokens")
    if arabic_ratio(clean) < p.min_arabic_ratio:
        issues.append("low_arabic")
    return issues

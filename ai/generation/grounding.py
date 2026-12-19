"""Deterministic hallucination check (sentence-level support) + lexical overlap helper.

A sentence is SUPPORTED when enough of its content words (light-stemmed, stop-words removed) occur in the passages it
cites (or in all context passages if it cites none), and every number it contains occurs in those passages.
This is a cheap lexical heuristic, not an NLI model: paraphrases can score lower, so thresholds MUST be calibrated
on the golden set (scripts/evaluate_rag.py) before being trusted. It catches invented numbers/names/facts well."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping

from ai.preprocessing.arabic import normalize_arabic
from ai.retrieval.bm25 import tokenize

_STOP = frozenset(tokenize(
    "في من على الى إلى عن ان أن إن هذا هذه ذلك تلك التي الذي الذين اللذان ما هو هي هم هن كان كانت يكون تكون ثم او أو "
    "قد لا لم لن كل بعد قبل عند مع بين حتى اذا إذا لكن غير هناك حيث كما اي أي ايضا أيضا فقط بها به له لها هنا هناك "
    "the a an of in on to is are was were and or for with", light_stem=True))
_NUM = re.compile(r"\d+(?:[.,]\d+)?")
_MARKER = re.compile(r"\[\s*S\d+(?:\s*[,،]\s*S\d+)*\s*\]")
_SPLIT = re.compile(r"(?<=[.!?؟؛])\s+|\n+")


def content_tokens(text: str) -> set[str]:
    return {t for t in tokenize(_MARKER.sub(" ", text), light_stem=True) if t not in _STOP and not t.isdigit()}


def numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUM.findall(normalize_arabic(text))}


_LEADING_MARKERS = re.compile(r"^\s*((?:\[\s*S\d+(?:\s*[,،]\s*S\d+)*\s*\]\s*)+)(.*)$", re.DOTALL)


def split_sentences(answer: str) -> list[str]:
    """Split into sentences; a citation marker that lands AFTER the full stop belongs to the previous sentence."""
    out: list[str] = []
    for frag in _SPLIT.split(answer):
        if not frag or not frag.strip():
            continue
        m = _LEADING_MARKERS.match(frag)
        if m and out:
            out[-1] += " " + m.group(1).strip()
            frag = m.group(2)
            if not frag.strip():
                continue
        out.append(frag.strip())
    return out


def lexical_overlap(question: str, texts: list[str]) -> float:
    """Fraction of the question's content words that appear in the given passages (0..1)."""
    q = content_tokens(question)
    if not q:
        return 0.0
    pool: set[str] = set()
    for t in texts:
        pool |= content_tokens(t)
    return len(q & pool) / len(q)


@dataclass
class SentenceCheck:
    text: str
    support: float
    bad_numbers: list[str] = field(default_factory=list)
    supported: bool = True


@dataclass
class GroundingReport:
    sentences: list[SentenceCheck]
    score: float                                   # mean support over sentences that have content words (1.0 if none)

    @property
    def removed(self) -> list[SentenceCheck]:
        return [s for s in self.sentences if not s.supported]

    def kept_text(self) -> str:
        return " ".join(s.text for s in self.sentences if s.supported).strip()


def check_grounding(answer: str, passages_by_alias: Mapping[str, str], min_support: float = 0.4) -> GroundingReport:
    checks: list[SentenceCheck] = []
    pool_all = " ".join(passages_by_alias.values())
    for sent in split_sentences(answer):
        aliases = re.findall(r"S\d+", " ".join(_MARKER.findall(sent)))
        pool = " ".join(passages_by_alias[a] for a in aliases if a in passages_by_alias) or pool_all
        toks = content_tokens(sent)
        support = (len(toks & content_tokens(pool)) / len(toks)) if toks else 1.0
        bad = sorted(numbers(_MARKER.sub(" ", sent)) - numbers(pool))
        checks.append(SentenceCheck(sent, support, bad, support >= min_support and not bad))
    scored = [c.support for c in checks]
    return GroundingReport(checks, (sum(scored) / len(scored)) if scored else 1.0)

"""Arabic-aware text segmentation primitives. Everything works on character OFFSETS into the original string so
chunks are always exact slices of `clean_text` (traceable, no re-assembly). Words are never split here.

Heading detection is a HEURISTIC (a short, unpunctuated line followed by more text); after cleaning, wiki heading
markers are gone, so this cannot be exact. Its prevalence must be checked on real data."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

SPLITTER_IMPL_VERSION = "splitter-1"

_ENDERS = ".!؟?؛…"                         # sentence enders (Arabic question mark / semicolon included)
_CLOSERS = "\"'»”’)]}"                      # closing marks that stay glued to the sentence they close
_OPENERS = "([{\"'«“‘"
_ABBREV = frozenset({"dr", "mr", "mrs", "ms", "prof", "vs", "no", "st", "jr", "sr"})
_BLANK = re.compile(r"\n[ \t\r]*\n\s*")      # paragraph separator = blank line(s)
_WORD = re.compile(r"\S+")
_HEADING_STOP = ".!؟?؛،,:;"
_HEADING_MAX_CHARS, _HEADING_MAX_WORDS = 80, 8
CLAUSE_LEVELS = ("؛;", ":", "،,")             # fallbacks for sentences that exceed the token budget


@dataclass(frozen=True)
class Seg:
    start: int
    end: int
    heading: bool = False


def pattern_fingerprint() -> str:
    parts = (SPLITTER_IMPL_VERSION, _ENDERS, _CLOSERS, _OPENERS, tuple(sorted(_ABBREV)), _BLANK.pattern,
             _HEADING_STOP, _HEADING_MAX_CHARS, _HEADING_MAX_WORDS, CLAUSE_LEVELS)
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:12]


def _emit(out: list, text: str, a: int, b: int) -> None:
    while a < b and text[a].isspace():
        a += 1
    while b > a and text[b - 1].isspace():
        b -= 1
    if b > a:
        out.append((a, b))


def split_lines(text: str, a: int = 0, b: int | None = None) -> list[tuple[int, int]]:
    b = len(text) if b is None else b
    out: list = []
    start = a
    for i in range(a, b):
        if text[i] == "\n":
            _emit(out, text, start, i)
            start = i + 1
    _emit(out, text, start, b)
    return out


def split_paragraphs(text: str) -> list[tuple[int, int]]:
    out: list = []
    pos = 0
    for m in _BLANK.finditer(text):
        _emit(out, text, pos, m.start())
        pos = m.end()
    _emit(out, text, pos, len(text))
    return out


def _dot_ends_sentence(text: str, line_start: int, sent_start: int, dot: int) -> bool:
    toks = text[sent_start:dot].split()
    tok = toks[-1] if toks else ""
    core = tok.strip(_CLOSERS + _OPENERS)
    if len(core) == 1 and core.isalpha():            # initials: "د." / "م." / "A."
        return False
    if core.lower() in _ABBREV:
        return False
    if core.isdigit() and sent_start == line_start and text[sent_start:dot].strip() == tok:   # list numbering "1."
        return False
    return True


def split_sentences(text: str, a: int, b: int) -> list[tuple[int, int]]:
    """Sentences inside ONE line [a, b). A boundary needs an ender followed by whitespace/end, so '3.5' never splits."""
    out: list = []
    start, i = a, a
    while i < b:
        c = text[i]
        if c in _ENDERS:
            j = i + 1
            while j < b and (text[j] in _ENDERS or text[j] in _CLOSERS):
                j += 1
            at_end = j >= b or text[j].isspace()
            if at_end and not (c == "." and j == i + 1 and not _dot_ends_sentence(text, a, start, i)):
                _emit(out, text, start, j)
                start = j
            i = j
        else:
            i += 1
    _emit(out, text, start, b)
    return out


def looks_like_heading(s: str) -> bool:
    s = s.strip()
    if not s or len(s) > _HEADING_MAX_CHARS or len(s.split()) > _HEADING_MAX_WORDS:
        return False
    if "|" in s or any(ch in _HEADING_STOP for ch in s):
        return False
    return any(ch.isalpha() for ch in s)


def segment_sentences(text: str, a: int = 0, b: int | None = None) -> list[Seg]:
    """Lines -> sentences. A heading-like line followed by more lines becomes one sticky Seg(heading=True)."""
    b = len(text) if b is None else b
    lines = split_lines(text, a, b)
    multi = len(lines) > 1
    out: list[Seg] = []
    for idx, (ls, le) in enumerate(lines):
        sents = split_sentences(text, ls, le)
        if multi and idx < len(lines) - 1 and len(sents) == 1 and looks_like_heading(text[ls:le]):
            out.append(Seg(ls, le, True))
        else:
            out.extend(Seg(s, e) for s, e in sents)
    return out


def split_blocks(text: str) -> list[Seg]:
    blocks = split_paragraphs(text)
    multi = len(blocks) > 1
    out = []
    for idx, (s, e) in enumerate(blocks):
        single_line = "\n" not in text[s:e]
        out.append(Seg(s, e, multi and idx < len(blocks) - 1 and single_line and looks_like_heading(text[s:e])))
    return out


def split_after(text: str, a: int, b: int, chars: str) -> list[tuple[int, int]]:
    """Cut after each char in `chars` that is followed by whitespace/end (so decimals like 3,5 are not cut)."""
    out: list = []
    start = a
    for i in range(a, b):
        if text[i] in chars and (i + 1 >= b or text[i + 1].isspace()):
            _emit(out, text, start, i + 1)
            start = i + 1
    _emit(out, text, start, b)
    return out


def word_spans(text: str, a: int, b: int) -> list[tuple[int, int]]:
    return [(a + m.start(), a + m.end()) for m in _WORD.finditer(text[a:b])]

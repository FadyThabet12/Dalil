"""Citation validation (Member 4).

Every displayed citation must resolve to a passage retrieved for THIS answer.
Unknown markers are stripped from the answer and reported.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

_GROUP = re.compile(r"\[\s*(S\d+(?:\s*[,،]\s*S\d+)*)\s*\]")
_ONE = re.compile(r"S\d+")


@dataclass(frozen=True)
class CitationResult:
    clean_answer: str
    cited_passage_ids: tuple[str, ...]   # resolved, de-duplicated, in order of appearance
    invalid_markers: tuple[str, ...]


def validate_citations(answer: str, alias_to_passage_id: Mapping[str, str]) -> CitationResult:
    cited: list[str] = []
    invalid: list[str] = []

    def repl(m: re.Match) -> str:
        good = []
        for alias in _ONE.findall(m.group(1)):
            pid = alias_to_passage_id.get(alias)
            if pid is None:
                invalid.append(alias)
            else:
                good.append(alias)
                if pid not in cited:
                    cited.append(pid)
        return f"[{', '.join(good)}]" if good else ""

    clean = _GROUP.sub(repl, answer)
    clean = re.sub(r"[ \t]{2,}", " ", clean).strip()
    return CitationResult(clean, tuple(cited), tuple(invalid))

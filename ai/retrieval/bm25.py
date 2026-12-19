"""Pure-Python BM25 over normalised Arabic text (sparse retrieval for hybrid search).

`light_stem` strips only the definite-article / common clitic prefixes. It is a HYPOTHESIS to be measured
(it can also hurt), so it is a switch, not a default."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Sequence

from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic

_TOKEN = re.compile(r"\w+", re.UNICODE)
_PREFIXES = ("وال", "بال", "كال", "فال", "لل", "ال")


def tokenize(text: str, norm: NormalizationConfig | None = NormalizationConfig(), light_stem: bool = False) -> list[str]:
    t = normalize_arabic(text, norm) if norm is not None else text
    toks = [w for w in _TOKEN.findall(t.lower()) if len(w) > 1]
    if light_stem:
        out = []
        for w in toks:
            for pre in _PREFIXES:
                if w.startswith(pre) and len(w) - len(pre) >= 3:
                    w = w[len(pre):]
                    break
            out.append(w)
        toks = out
    return toks


class BM25Index:
    def __init__(self, ids: Sequence[str], texts: Sequence[str], k1: float = 1.5, b: float = 0.75,
                 norm: NormalizationConfig | None = NormalizationConfig(), light_stem: bool = False):
        if len(ids) != len(texts):
            raise ValueError("ids/texts length mismatch")
        self.ids, self.k1, self.b, self.norm, self.light_stem = list(ids), k1, b, norm, light_stem
        self._post: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self._len: list[int] = []
        for i, t in enumerate(texts):
            toks = tokenize(t, norm, light_stem)
            self._len.append(len(toks))
            for term, tf in Counter(toks).items():
                self._post[term].append((i, tf))
        n = len(self.ids)
        self._avg = (sum(self._len) / n) if n else 0.0
        self._idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self._post.items()}

    def search(self, query: str, k: int) -> list[tuple[str, float]]:
        scores: dict[int, float] = defaultdict(float)
        for term in set(tokenize(query, self.norm, self.light_stem)):
            idf = self._idf.get(term)
            if idf is None:
                continue
            for i, tf in self._post[term]:
                denom = tf + self.k1 * (1 - self.b + self.b * self._len[i] / (self._avg or 1.0))
                scores[i] += idf * tf * (self.k1 + 1) / denom
        top = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]     # deterministic tie-break
        return [(self.ids[i], s) for i, s in top]

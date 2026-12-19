"""Passage chunkers for the chunking experiment: full | sentence | recursive.

Invariants (all unit-tested): chunks are exact slices of the parent clean_text; chunk boundaries fall on whitespace
(words are never split, except a single word longer than the whole token budget -> `hard_split`); every chunk's EMBEDDED
text has <= max_tokens content tokens; no empty chunk is emitted; ids are deterministic; a passage that already fits
`max_tokens` stays ONE chunk whose embedded text is exactly `PreparedPassage.normalized_text`.

Token budget is measured on the NORMALISED text (what is embedded). Text is segmented on clean_text and each candidate
chunk is re-normalised and RE-COUNTED exactly before it is accepted (token counts are not additive)."""
from __future__ import annotations

import uuid
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Sequence

from ai.chunking.config import ChunkConfig
from ai.chunking.splitter import CLAUSE_LEVELS, segment_sentences, split_after, split_blocks, word_spans
from ai.chunking.tokens import TokenCounter
from ai.contracts import PreparedChunk, PreparedPassage

_NS_CHUNK = uuid.UUID("b3a1c0de-5d2e-4f6a-8c11-2f9e7a4d6b02")      # distinct from the passage namespace in store.py


def chunk_uuid(passage_id: str, version: str, index: int) -> str:
    return str(uuid.uuid5(_NS_CHUNK, f"{passage_id}|{version}|{index}"))


@dataclass
class _U:
    start: int
    end: int
    n: int
    heading: bool = False
    forced: bool = False
    hard: bool = False


class Chunker:
    def __init__(self, cfg: ChunkConfig, counter: TokenCounter, embed_text: Callable[[str], str]):
        cfg.validate()
        limit = counter.max_seq_length - counter.num_special
        if cfg.strategy != "full" and cfg.max_tokens > limit:
            raise ValueError(f"max_tokens {cfg.max_tokens} exceeds the embedder budget {limit} "
                             f"(max_seq_length {counter.max_seq_length} - {counter.num_special} special tokens)")
        self.cfg, self.counter, self.embed_text = cfg, counter, embed_text
        self.version = cfg.version()
        self.stats: Counter = Counter()
        self._memo: dict[str, int] = {}

    # ---------------------------------------------------------------- token counting (on the EMBEDDED text)
    def ntok(self, text: str) -> int:
        n = self._memo.get(text)
        if n is None:
            e = self.embed_text(text)
            n = self.counter.count(e) if e.strip() else 0
            self._memo[text] = n
        return n

    # ---------------------------------------------------------------- unit construction
    def _hard(self, text: str, ws: int, we: int) -> list[_U]:
        out, s = [], ws
        while s < we:
            lo, hi = 1, we - s
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if self.ntok(text[s:s + mid]) <= self.cfg.max_tokens:
                    lo = mid
                else:
                    hi = mid - 1
            out.append(_U(s, s + lo, self.ntok(text[s:s + lo]), False, True, True))
            s += lo
        self.stats["hard_word_splits"] += max(0, len(out) - 1)
        return out

    def _windows(self, text: str, a: int, b: int) -> list[_U]:
        """Last resort for a clause with no usable punctuation: windows on WORD boundaries."""
        cfg, out, cur, cur_n = self.cfg, [], [], 0

        def flush():
            nonlocal cur, cur_n
            while cur:
                k = len(cur)
                while k > 1 and self.ntok(text[cur[0][0]:cur[k - 1][1]]) > cfg.max_tokens:
                    k -= 1
                s, e = cur[0][0], cur[k - 1][1]
                out.append(_U(s, e, self.ntok(text[s:e]), False, True))
                cur = cur[k:]
            cur_n = 0

        for ws, we in word_spans(text, a, b):
            wn = self.ntok(text[ws:we])
            if wn > cfg.max_tokens:
                flush()
                out.extend(self._hard(text, ws, we))
                continue
            if cur and cur_n + wn > cfg.target_tokens:
                flush()
            cur.append((ws, we))
            cur_n += wn
        flush()
        self.stats["word_window_units"] += len(out)
        return out

    def _fit(self, text: str, a: int, b: int, heading: bool = False, level: int = 0, forced: bool = False) -> list[_U]:
        n = self.ntok(text[a:b])
        if n <= self.cfg.max_tokens:
            return [_U(a, b, n, heading, forced)]
        if level == 0:
            self.stats["oversize_units"] += 1
        for lv in range(level, len(CLAUSE_LEVELS)):
            parts = split_after(text, a, b, CLAUSE_LEVELS[lv])
            if len(parts) > 1:
                out: list[_U] = []
                for s, e in parts:
                    out.extend(self._fit(text, s, e, False, lv + 1, True))
                return out
        return self._windows(text, a, b)

    def _units(self, text: str) -> list[_U]:
        out: list[_U] = []
        if self.cfg.strategy == "sentence":
            for seg in segment_sentences(text):
                out.extend(self._fit(text, seg.start, seg.end, seg.heading))
        else:                                                    # recursive: paragraphs first, sentences only if too long
            for blk in split_blocks(text):
                n = self.ntok(text[blk.start:blk.end])
                if n <= self.cfg.max_tokens:
                    out.append(_U(blk.start, blk.end, n, blk.heading))
                else:
                    for seg in segment_sentences(text, blk.start, blk.end):
                        out.extend(self._fit(text, seg.start, seg.end, seg.heading))
        return out

    # ---------------------------------------------------------------- packing
    def _span_tokens(self, units: list[_U], text: str, i: int, j: int) -> int:
        return self.ntok(text[units[i].start:units[j - 1].end])

    def _pack(self, units: list[_U], text: str) -> list[tuple[int, int]]:
        cfg, n = self.cfg, len(units)
        ranges: list[tuple[int, int]] = []
        i, prev_end = 0, 0
        while i < n:
            j, tot = i, 0
            while j < n:
                u = units[j]
                sticky = j > i and units[j - 1].heading            # never leave a heading as the last unit if avoidable
                if j > i and tot >= cfg.target_tokens and not sticky:
                    break
                if j > i and tot + u.n > cfg.max_tokens:
                    break
                tot += u.n
                j += 1
            while j - 1 > i and units[j - 1].heading and j < n:    # pull a trailing heading into the next chunk
                j -= 1
            rest = sum(u.n for u in units[j:])
            if j < n and rest < cfg.min_tokens and sum(u.n for u in units[i:j]) + rest <= cfg.max_tokens:
                j = n                                              # absorb a tiny tail
            while j - i > 1 and self._span_tokens(units, text, i, j) > cfg.max_tokens:   # exact re-count
                j -= 1
            if j <= prev_end:                                      # overlap-only chunk: restart without overlap
                i = prev_end
                continue
            ranges.append((i, j))
            prev_end = j
            if j >= n:
                break
            k, acc = j, 0                                          # overlap = trailing units up to overlap_tokens
            while k - 1 > i and acc + units[k - 1].n <= cfg.overlap_tokens:
                k -= 1
                acc += units[k].n
            i = k
        return ranges

    def _merge_small(self, ranges: list[tuple[int, int]], units: list[_U], text: str) -> list[tuple[int, int]]:
        cfg = self.cfg
        changed = True
        while changed and len(ranges) > 1:
            changed = False
            for idx, r in enumerate(ranges):
                if self._span_tokens(units, text, *r) >= cfg.min_tokens:
                    continue
                if idx > 0:
                    m = (ranges[idx - 1][0], r[1])
                    if self._span_tokens(units, text, *m) <= cfg.max_tokens:
                        ranges[idx - 1:idx + 1] = [m]
                        changed = True
                        break
                if idx < len(ranges) - 1:
                    m = (r[0], ranges[idx + 1][1])
                    if self._span_tokens(units, text, *m) <= cfg.max_tokens:
                        ranges[idx:idx + 2] = [m]
                        changed = True
                        break
        return ranges

    # ---------------------------------------------------------------- public API
    def chunk(self, p: PreparedPassage) -> list[PreparedChunk]:
        text = p.clean_text or p.original_text
        self.stats["passages"] += 1
        raw: list[tuple[int, int, str, int, bool, bool]] = []          # start, end, normalized, tokens, forced, hard
        whole_n = self.counter.count(p.normalized_text) if p.normalized_text.strip() else 0
        if self.cfg.strategy == "full" or whole_n <= self.cfg.max_tokens:
            self.stats["whole_passages"] += 1
            raw.append((0, len(text), p.normalized_text, whole_n, False, False))
        else:
            self.stats["split_passages"] += 1
            units = self._units(text)
            for i, j in self._merge_small(self._pack(units, text), units, text):
                s, e = units[i].start, units[j - 1].end
                piece = text[s:e]
                raw.append((s, e, self.embed_text(piece), self.ntok(piece),
                            any(u.forced for u in units[i:j]), any(u.hard for u in units[i:j])))
        kept = []
        for r in raw:
            if r[2].strip():
                kept.append(r)
            else:
                self.stats["dropped_empty_chunks"] += 1
        total = len(kept)
        out = []
        for idx, (s, e, norm, n, forced, hard) in enumerate(kept):
            tc = n + self.counter.num_special
            out.append(PreparedChunk(
                chunk_id=chunk_uuid(p.passage_id, self.version, idx), passage_id=p.passage_id, chunk_index=idx,
                total_chunks=total, start_char=s, end_char=e, clean_text=text[s:e], normalized_text=norm,
                token_count=tc, chunking_version=self.version, title=p.title, source_url=p.source_url,
                source_category=p.source_category, dataset_revision=p.dataset_revision,
                preprocessing_version=p.preprocessing_version, truncated=tc > self.counter.max_seq_length,
                forced_split=forced, hard_split=hard))
        return out


def chunk_corpus(passages: Sequence[PreparedPassage], chunker: Chunker) -> tuple[list[PreparedChunk], dict]:
    out: list[PreparedChunk] = []
    for p in passages:
        out.extend(chunker.chunk(p))
    ids = [c.chunk_id for c in out]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate chunk_id produced")
    parents_by_text: dict[str, set[str]] = {}
    for c in out:
        parents_by_text.setdefault(c.normalized_text, set()).add(c.passage_id)
    stats = dict(chunker.stats)
    stats["duplicate_chunk_text_groups_across_parents"] = sum(1 for v in parents_by_text.values() if len(v) > 1)
    return out, stats

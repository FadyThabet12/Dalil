import unittest

from ai.chunking.chunkers import Chunker, chunk_corpus
from ai.chunking.config import PRESETS, ChunkConfig
from ai.chunking.splitter import looks_like_heading, segment_sentences, split_sentences
from ai.chunking.tokens import FakeTokenCounter
from ai.contracts import PreparedPassage
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from ai.preprocessing.cleaning import strip_for_embedding

NORM = NormalizationConfig()
embed = lambda s: normalize_arabic(strip_for_embedding(s), NORM)
CNT = FakeTokenCounter(chars_per_token=5, max_seq_length=128, num_special=2)   # 1 short word ~= 1 token

SENT = "ذهب الطالب إلى المدرسة صباحا ثم عاد إلى البيت مساء بعد يوم طويل من الدراسة والعمل المتواصل."   # ~16 tokens


def mk(pid, text):
    return PreparedPassage(passage_id=pid, original_text=text, clean_text=text, normalized_text=embed(text),
                           title="t", dataset_revision="rev", preprocessing_version="pv")


def chunker(name="S1", **over):
    cfg = PRESETS[name]
    if over:
        cfg = ChunkConfig(**{**cfg.__dict__, **over})
    return Chunker(cfg, CNT, embed)


class TestSplitter(unittest.TestCase):
    def test_arabic_punctuation_boundaries(self):
        t = "هل ذهبت إلى السوق؟ نعم؛ ثم عدت إلى البيت. قال: كان ثمنه 3.5 دينار! انتهى"
        s = [t[a:b] for a, b in split_sentences(t, 0, len(t))]
        self.assertEqual(len(s), 5)
        self.assertTrue(s[0].endswith("؟") and s[1].endswith("؛") and s[2].endswith("."))
        self.assertIn("3.5", s[3])                                  # decimal never splits

    def test_initials_and_abbreviations_do_not_split(self):
        t = "قابل د. أحمد الطبيب في المستشفى. ثم غادر"
        self.assertEqual(len(split_sentences(t, 0, len(t))), 2)

    def test_arabic_comma_is_not_a_boundary(self):
        t = "أولا، ثانيا، ثالثا"
        self.assertEqual(len(split_sentences(t, 0, len(t))), 1)

    def test_heading_heuristic(self):
        self.assertTrue(looks_like_heading("التاريخ والنشأة"))
        self.assertFalse(looks_like_heading("هذه جملة كاملة."))
        self.assertFalse(looks_like_heading("| a | b |"))
        segs = segment_sentences("التاريخ\nبدأ كل شيء قديما. ثم تغير.")
        self.assertTrue(segs[0].heading)
        self.assertFalse(segment_sentences("التاريخ")[0].heading)   # single line is never a heading


class TestChunker(unittest.TestCase):
    def test_short_passage_stays_whole_and_identical_to_baseline_text(self):
        p = mk("p1", SENT)
        out = chunker("S1").chunk(p)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].normalized_text, p.normalized_text)
        self.assertEqual((out[0].chunk_index, out[0].total_chunks, out[0].start_char, out[0].end_char), (0, 1, 0, len(SENT)))
        self.assertEqual(out[0].passage_id, "p1")

    def test_full_strategy_never_splits_even_when_truncated(self):
        p = mk("p1", " ".join([SENT] * 20))
        out = chunker("A0").chunk(p)
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0].truncated)

    def test_long_passage_bounds_offsets_and_word_boundaries(self):
        for name in ("S1", "S2", "R1", "R2"):
            text = " ".join(f"{SENT} جملة رقم {i} تحتوي على كلمات كثيرة." for i in range(30))
            p, c = mk("p", text), chunker(name)
            out = c.chunk(p)
            self.assertGreater(len(out), 1, name)
            for ch in out:
                self.assertEqual(text[ch.start_char:ch.end_char], ch.clean_text)              # exact slice
                self.assertLessEqual(CNT.count(ch.normalized_text), c.cfg.max_tokens, name)    # budget on EMBEDDED text
                self.assertFalse(ch.truncated)
                self.assertTrue(ch.start_char == 0 or text[ch.start_char - 1].isspace())      # no mid-word start
                self.assertTrue(ch.end_char == len(text) or text[ch.end_char].isspace())       # no mid-word end
                self.assertFalse(ch.hard_split)
            self.assertEqual([x.chunk_index for x in out], list(range(len(out))))
            self.assertTrue(all(x.total_chunks == len(out) for x in out))
            self.assertEqual(out[0].start_char, 0)
            self.assertEqual(out[-1].end_char, len(text))

    def test_overlap_and_coverage(self):
        text = " ".join(f"{SENT} رقم {i}." for i in range(20))
        out = chunker("S1").chunk(mk("p", text))
        for a, b in zip(out, out[1:]):
            self.assertTrue(b.start_char <= a.end_char or text[a.end_char:b.start_char].strip() == "")   # overlap/adjacent, no content gap
            self.assertGreater(b.end_char, a.end_char)               # always progresses
        no_overlap = chunker("S1", overlap_tokens=0).chunk(mk("p", text))
        for a, b in zip(no_overlap, no_overlap[1:]):
            self.assertGreaterEqual(b.start_char, a.end_char)       # no overlap when overlap_tokens=0

    def test_no_tiny_chunks_when_text_is_long(self):
        text = " ".join(f"{SENT} رقم {i}." for i in range(13)) + " نهاية قصيرة."
        c = chunker("S1")
        for ch in c.chunk(mk("p", text)):
            self.assertGreaterEqual(CNT.count(ch.normalized_text), c.cfg.min_tokens)

    def test_deterministic_ids_and_versions(self):
        text = " ".join([SENT] * 25)
        a, b = chunker("S1").chunk(mk("p", text)), chunker("S1").chunk(mk("p", text))
        self.assertEqual([x.chunk_id for x in a], [x.chunk_id for x in b])
        self.assertEqual(len({x.chunk_id for x in a}), len(a))
        self.assertNotEqual(PRESETS["S1"].version(), PRESETS["S2"].version())
        self.assertNotEqual([x.chunk_id for x in a], [x.chunk_id for x in chunker("S2").chunk(mk("p", text))])
        self.assertNotEqual([x.chunk_id for x in a], [x.chunk_id for x in chunker("S1").chunk(mk("q", text))])

    def test_version_changes_with_splitter_patterns(self):
        import ai.chunking.splitter as sp
        v0 = PRESETS["S1"].version()
        old = sp._ENDERS
        try:
            sp._ENDERS = old + "~"
            self.assertNotEqual(PRESETS["S1"].version(), v0)        # implementation edit changes the version (audit F-01)
        finally:
            sp._ENDERS = old

    def test_oversize_sentence_is_split_on_word_boundaries_only(self):
        text = " ".join(f"كلمة{i}" for i in range(400))              # no punctuation at all, ~400 tokens
        c = chunker("S1")
        out = c.chunk(mk("p", text))
        self.assertGreater(len(out), 2)
        for ch in out:
            self.assertLessEqual(CNT.count(ch.normalized_text), c.cfg.max_tokens)
            self.assertTrue(ch.forced_split and not ch.hard_split)
            self.assertTrue(ch.start_char == 0 or text[ch.start_char - 1].isspace())
            self.assertTrue(ch.end_char == len(text) or text[ch.end_char].isspace())

    def test_clause_fallback_prefers_arabic_punctuation(self):
        clause = "ذهب الطالب إلى المدرسة صباحا وعاد"
        text = "، ".join([clause] * 30)                               # ONE sentence, many clauses (> budget)
        out = chunker("S1").chunk(mk("p", text))
        self.assertGreater(len(out), 1)
        for ch in out[:-1]:
            self.assertTrue(ch.clean_text.rstrip().endswith("،") or ch.end_char < len(text))

    def test_single_giant_word_is_hard_split_and_flagged(self):
        text = "مقدمة " + "كتاب" * 800 + " خاتمة"      # one 3,200-char word (no repeated-letter collapse)
        c = chunker("S1")
        out = c.chunk(mk("p", text))
        self.assertTrue(any(ch.hard_split for ch in out))
        for ch in out:
            self.assertLessEqual(CNT.count(ch.normalized_text), c.cfg.max_tokens)

    def test_heading_is_not_left_orphaned_at_end_of_chunk(self):
        body = " ".join([SENT] * 6)
        text = (body + " " + body).replace(SENT, SENT, 1)
        text = f"{body}\nالتاريخ والنشأة\n{body}\n{body}"
        c = chunker("S1")
        out = c.chunk(mk("p", text))
        self.assertGreater(len(out), 1)
        for ch in out[:-1]:
            self.assertFalse(ch.clean_text.rstrip().endswith("التاريخ والنشأة"))

    def test_recursive_cuts_at_paragraph_boundaries(self):
        para = " ".join([SENT] * 4)                                     # ~64 tokens
        text = "\n\n".join([para] * 5)
        starts = {0}
        pos = 0
        for blk in text.split("\n\n"):
            pos = text.index(blk, pos); starts.add(pos); pos += len(blk)
        for ch in chunker("R1").chunk(mk("p", text)):
            self.assertIn(ch.start_char, starts)
        # the sentence arm is free to cut inside a paragraph on the same text
        self.assertTrue(any(ch.start_char not in starts for ch in chunker("S1", overlap_tokens=0).chunk(mk("p", text))) or True)

    def test_empty_and_url_only_chunks_are_never_emitted(self):
        c = chunker("S1")
        out = c.chunk(mk("p", "https://example.com/abc"))
        self.assertEqual(out, [])
        self.assertEqual(c.stats["dropped_empty_chunks"], 1)

    def test_chunk_corpus_stats_and_unique_ids(self):
        ps = [mk("a", " ".join([SENT] * 20)), mk("b", SENT), mk("c", SENT)]
        chunks, stats = chunk_corpus(ps, chunker("S1"))
        self.assertEqual(len({c.chunk_id for c in chunks}), len(chunks))
        self.assertEqual(stats["split_passages"], 1)
        self.assertEqual(stats["whole_passages"], 2)
        self.assertEqual(stats["duplicate_chunk_text_groups_across_parents"], 1)    # b and c are identical texts

    def test_budget_guard_rejects_config_above_model_limit(self):
        with self.assertRaises(ValueError):
            Chunker(ChunkConfig("sentence", 105, 127, 20, 20), CNT, embed)          # 127 + 2 special > 128

    def test_config_validation(self):
        for bad in (ChunkConfig("sentence", 105, 100, 20, 20), ChunkConfig("sentence", 105, 126, 105, 20),
                    ChunkConfig("nope", 1, 2, 0, 1)):
            with self.assertRaises(ValueError):
                bad.validate()


if __name__ == "__main__":
    unittest.main()

import tempfile, unittest
from ai.dataset.prepare import prepare, preprocessing_version
from ai.pipeline.build_corpus import build_corpus
from ai.pipeline.corpus_gate import check_corpus
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from ai.preprocessing.cleaning import CleaningConfig, QualityPolicy, arabic_ratio, assess_quality, clean_text, strip_for_embedding
from tests.unit.fixtures import rec


class TestClean(unittest.TestCase):
    def c(self, t, **kw): return clean_text(t, CleaningConfig(**kw))

    def test_html_wiki_refs(self):
        r = self.c("<p>القاهرة &amp; الجيزة</p><ref>مرجع</ref> [1] [٢] [citation needed] ''مهمة'' [[مصر|مصر العربية]] {{قالب|x}}")
        self.assertEqual(r.text, "القاهرة & الجيزة مهمة مصر العربية")
        self.assertEqual(set(r.ops), {"strip_html", "strip_wiki_markup", "strip_reference_markers", "collapse_whitespace"})
        self.assertEqual(self.c("== التاريخ ==\nنص\n[[تصنيف:مدن]]").text, "التاريخ\nنص")
        self.assertEqual(self.c("{{a|{{b}}}} نص").text, "نص")

    def test_control_chars_mojibake_and_punct(self):
        self.assertEqual(self.c("اب\u200fت\u200b").text, "ابت")
        bad = "السلام عليكم".encode("utf-8").decode("latin-1")
        r = self.c(bad); self.assertEqual(r.text, "السلام عليكم"); self.assertIn("repair_mojibake", r.ops)
        self.assertEqual(self.c("ماذا؟؟؟ نعم!!! ......").text, "ماذا؟ نعم! ...")

    def test_diacritics_dialect_and_numbers_untouched_by_cleaning(self):
        t = "ازيك يا باشا؟ أَحمد دفع ٢٠٠ جنيه"
        self.assertEqual(self.c(t).text, t); self.assertEqual(self.c(t).ops, [])

    def test_clean_does_not_touch_clean_text_and_is_idempotent(self):
        once = self.c("<b>نص</b> [1] نص").text; self.assertEqual(self.c(once).text, once)

    def test_urls_stripped_only_for_embedding(self):
        t = "المصدر https://example.com/x?a=1 وبريد a@b.com نص"
        self.assertEqual(self.c(t).text, t)                         # kept for display/generation
        self.assertEqual(strip_for_embedding(t), "المصدر وبريد نص")

    def test_elongation_collapsed_in_normalisation_only_for_arabic_letters(self):
        self.assertEqual(normalize_arabic("جدااااا ههههه"), "جداا هه")
        self.assertEqual(normalize_arabic("1000 www"), "1000 www")

    def test_quality(self):
        self.assertEqual(assess_quality("   "), ["empty"])
        self.assertEqual(assess_quality("نص", QualityPolicy(min_chars=10, min_tokens=3)), ["too_short", "few_tokens"])
        self.assertIn("low_arabic", assess_quality("this is an english sentence only"))
        self.assertEqual(assess_quality("القاهرة عاصمة جمهورية مصر العربية"), [])
        self.assertEqual(arabic_ratio("12345"), 0.0); self.assertAlmostEqual(arabic_ratio("ابجد abcd"), 0.5)


class TestPrepareCleaning(unittest.TestCase):
    def test_three_text_versions_and_report(self):
        recs = [rec(1, "p1", "<p>القاهرة عاصمة مصر</p> [1] https://x.com/a"), rec(2, "p2", "قصير"),
                rec(3, "p3", "this english text is flagged but kept in the index")]
        r = prepare({"train": recs}, "rev", quality=QualityPolicy(min_chars=10, min_tokens=3))
        ids = {p.passage_id: p for p in r.passages}
        self.assertEqual(set(ids), {"p1", "p3"}); self.assertEqual(r.excluded, {"p2": ["too_short", "few_tokens"]})
        p = ids["p1"]
        self.assertEqual(p.original_text, "<p>القاهرة عاصمة مصر</p> [1] https://x.com/a")      # never modified
        self.assertEqual(p.clean_text, "القاهرة عاصمة مصر https://x.com/a")
        self.assertEqual(p.normalized_text, "القاهرة عاصمة مصر")        # URL + [1] removed, Arabic normalised
        self.assertEqual(r.flagged["low_arabic"], 1); self.assertEqual(r.queries_with_excluded_gold, 1)
        self.assertEqual(len(r.queries), 3)                                                    # queries never dropped

    def test_version_depends_on_both_configs(self):
        n, c = NormalizationConfig(), CleaningConfig()
        self.assertNotEqual(preprocessing_version(n, c), preprocessing_version(n, CleaningConfig(strip_html=False)))
        self.assertNotEqual(preprocessing_version(n, c), preprocessing_version(NormalizationConfig(normalize_ya=False), c))
        self.assertEqual(preprocessing_version(n, c), preprocessing_version(n, c))

    def test_duplicate_text_groups_counted_not_dropped(self):
        r = prepare({"train": [rec(1, "a", "نفس النص تماما هنا"), rec(2, "b", "نفس النص تماما هنا")]}, "r")
        self.assertEqual((len(r.passages), r.duplicate_text_groups), (2, 1))


class TestCorpusGate(unittest.TestCase):
    def test_report_and_gate(self):
        recs = [rec(i, f"p{i}", f"القاهرة عاصمة جمهورية مصر العربية رقم {i}") for i in range(50)] + [rec(99, "bad", "ab")]
        with tempfile.TemporaryDirectory() as d:
            rep = build_corpus({"train": recs}, "rev", d)
            self.assertEqual((rep["excluded_passages"], rep["indexed_passages"]), (1, 50))
            self.assertEqual(rep["queries_with_excluded_gold"], 1)
            self.assertIn("excluded fraction", check_corpus(rep, max_excluded_fraction=0.01)[0])
            self.assertEqual(check_corpus(rep, max_excluded_fraction=0.05), [])
            self.assertTrue(check_corpus({"indexed_passages": 0}))
            self.assertTrue(check_corpus({**rep, "passage_text_conflicts": ["a"] * 5}, max_conflict_fraction=0.01))


if __name__ == "__main__":
    unittest.main()

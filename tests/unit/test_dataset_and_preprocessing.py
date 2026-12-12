import json, tempfile, unittest
from pathlib import Path
from ai.contracts import EvalQuery
from ai.dataset.prepare import prepare
from ai.dataset.schema import validate_records
from ai.dataset.splits import dev_split
from ai.pipeline.build_corpus import build_corpus
from ai.preprocessing.arabic import NormalizationConfig, normalize_arabic
from tests.unit.fixtures import TRAIN, TEST, rec


class TestArabic(unittest.TestCase):
    def test_alef_ya_tatweel_diacritics(self):
        self.assertEqual(normalize_arabic("أَحمـــد إلى آمنة"), "احمد الي امنة")

    def test_digits_and_whitespace(self):
        self.assertEqual(normalize_arabic("سنة  ٢٠٢٥\n"), "سنة 2025")

    def test_ta_marbuta_off_by_default_and_configurable(self):
        self.assertEqual(normalize_arabic("مدرسة"), "مدرسة")
        self.assertEqual(normalize_arabic("مدرسة", NormalizationConfig(normalize_ta_marbuta=True)), "مدرسه")

    def test_dialect_words_not_rewritten(self):
        self.assertEqual(normalize_arabic("ازيك يا باشا"), "ازيك يا باشا")

    def test_version_changes_with_config(self):
        self.assertNotEqual(NormalizationConfig().version(),
                            NormalizationConfig(remove_diacritics=False).version())


class TestPrepare(unittest.TestCase):
    def test_dedup_preserves_ids_and_original(self):
        res = prepare({"train": TRAIN, "test": TEST}, "rev1")
        self.assertEqual({p.passage_id for p in res.passages}, {"p_a", "p_b", "p_c"})
        self.assertEqual(len(res.queries), 5)
        p = next(p for p in res.passages if p.passage_id == "p_a")
        self.assertEqual(p.original_text, "القاهرة عاصمة مصر وأكبر مدنها")
        self.assertEqual(p.dataset_revision, "rev1")

    def test_original_text_kept_when_normalization_changes_it(self):
        r = prepare({"train": [rec(9, "p_z", "أَحمد")]}, "r")
        self.assertEqual(r.passages[0].original_text, "أَحمد")
        self.assertEqual(r.passages[0].normalized_text, "احمد")

    def test_conflict_reported_not_hidden(self):
        r = prepare({"train": [rec(1, "p", "نص أول"), rec(2, "p", "نص ثان")]}, "r")
        self.assertEqual(r.passage_text_conflicts, ["p"])
        self.assertEqual(r.passages[0].original_text, "نص أول")

    def test_invalid_records_skipped_and_counted(self):
        bad = rec(1, "p", "   ")
        r = prepare({"train": [bad, rec(2, "q", "نص")]}, "r")
        self.assertEqual(r.skipped_invalid, 1)
        self.assertEqual(len(r.passages), 1)

    def test_deterministic(self):
        a = prepare({"train": TRAIN, "test": TEST}, "r")
        b = prepare({"train": TRAIN, "test": TEST}, "r")
        self.assertEqual(a.passages, b.passages)


class TestValidation(unittest.TestCase):
    def test_reports_missing_blank_duplicate(self):
        recs = [rec(1, "p", "x"), rec(1, "p2", "y"), {"id": "r3", "query": "q"}, rec(4, "p", " ")]
        rep = validate_records(recs)
        self.assertEqual(rep.total, 4)
        self.assertEqual(rep.valid, 1)
        self.assertEqual(rep.issues["duplicate_record_id"], 1)
        self.assertEqual(rep.issues["missing_field:passage_id"], 1)
        self.assertEqual(rep.issues["blank_field:passage_text"], 1)


class TestSplits(unittest.TestCase):
    def test_dev_split_deterministic_disjoint_order_independent(self):
        qs = [EvalQuery(f"q{i}", "s", ("p",), "train") for i in range(500)]
        rest, dev = dev_split(qs, 0.1)
        rest2, dev2 = dev_split(list(reversed(qs)), 0.1)
        self.assertEqual({q.query_id for q in dev}, {q.query_id for q in dev2})
        self.assertFalse({q.query_id for q in dev} & {q.query_id for q in rest})
        self.assertEqual(len(rest) + len(dev), 500)
        self.assertTrue(20 < len(dev) < 90)


class TestBuildCorpus(unittest.TestCase):
    def test_report_is_computed_from_data(self):
        with tempfile.TemporaryDirectory() as d:
            rep = build_corpus({"train": TRAIN, "test": TEST}, "rev1", d)
            self.assertEqual(rep["unique_passages"], 3)
            self.assertEqual(rep["records_per_split"], {"train": 3, "test": 2})
            self.assertEqual(rep["dialect_counts"]["msa"], 2)
            lines = (Path(d) / "passages.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 3)
            self.assertIn("القاهرة", lines[0])          # not escaped, readable Arabic
            self.assertEqual(json.loads(lines[0])["dataset_revision"], "rev1")


if __name__ == "__main__":
    unittest.main()

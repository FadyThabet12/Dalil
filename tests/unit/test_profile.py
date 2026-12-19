import unittest
from ai.dataset.profile import profile
from tests.unit.fixtures import rec


class TestProfile(unittest.TestCase):
    def test_counts_overlap_conflicts_noise_and_preview(self):
        train = [rec(1, "a", "القاهرة عاصمة مصر وأكبر مدنها"), rec(2, "a", "القاهرة عاصمة مصر وأكبر مدنها"),
                 rec(3, "b", "| | رمز ال ويكي بيانات [1] جدول"), rec(4, "c", "نص أول طويل بما يكفي هنا"), rec(5, "c", "نص ثان مختلف طويل بما يكفي")]
        test = [rec(6, "a", "القاهرة عاصمة مصر وأكبر مدنها"), rec(7, "d", "ab")]
        p = profile({"train": train, "test": test}, n_samples=2)
        self.assertEqual(p["splits"]["train"]["rows"], 5); self.assertEqual(p["splits"]["train"]["unique_passages"], 3)
        self.assertEqual(p["splits"]["train"]["queries_per_passage"], {"min": 1, "median": 2, "max": 2})
        self.assertEqual(p["unique_passages_total"], 4)
        self.assertEqual(p["split_overlap"], {"shared_by_both_splits": 1, "only_in_test": 1, "only_in_train": 2})
        self.assertEqual(p["passage_ids_with_conflicting_texts"], 1)
        n = p["noise_rate_in_raw_passages"]
        self.assertEqual((n["pipe_table_residue"], n["wikidata_mentions"], n["reference_markers"]), (0.25, 0.25, 0.25))
        self.assertEqual(p["cleaning_preview"]["would_be_excluded"].get("too_short"), 1)     # 'ab'
        self.assertEqual(p["cleaning_preview"]["ops"].get("strip_reference_markers"), 1)
        self.assertEqual(len(p["samples"]), 2); self.assertTrue(all(len(s["text_start"]) <= 300 for s in p["samples"]))

    def test_empty_is_safe(self):
        self.assertEqual(profile({})["unique_passages_total"], 0)


if __name__ == "__main__":
    unittest.main()

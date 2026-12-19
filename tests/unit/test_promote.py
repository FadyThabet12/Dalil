import unittest
from ai.pipeline.indexing.indexer import ValidationOutcome
from ai.pipeline.indexing.promote import PromotionBlocked, promote, rollback


class Fake:
    def __init__(self): self.a = {"live": "old"}; self.calls = 0
    def get_alias(self, alias): return self.a.get(alias)
    def set_alias(self, alias, c): self.calls += 1; self.a[alias] = c


class TestPromote(unittest.TestCase):
    ok = ValidationOutcome([], [])

    def test_promotes_and_reports_previous_for_rollback(self):
        f = Fake(); r = promote(f, "live", "new", self.ok, True, [])
        self.assertEqual((f.a["live"], r.previous_collection, r.changed), ("new", "old", True))
        rollback(f, "live", r.previous_collection); self.assertEqual(f.a["live"], "old")

    def test_blocked_by_validation_or_gate_and_alias_untouched(self):
        for val, gate in ((ValidationOutcome(["bad"], []), True), (self.ok, False)):
            f = Fake()
            with self.assertRaises(PromotionBlocked): promote(f, "live", "new", val, gate, ["recall dropped"])
            self.assertEqual((f.a["live"], f.calls), ("old", 0))

    def test_idempotent_and_first_time_promotion(self):
        f = Fake(); self.assertFalse(promote(f, "live", "old", self.ok, True, []).changed); self.assertEqual(f.calls, 0)
        g = Fake(); g.a = {}; self.assertIsNone(promote(g, "live", "new", self.ok, True, []).previous_collection)


if __name__ == "__main__":
    unittest.main()

import unittest
from ai.contracts import EvalQuery
from ai.dataset.prepare import prepare
from ai.embeddings.base import HashingEmbedder
from ai.evaluation.calibration import auroc, calibrate_threshold
from ai.evaluation.golden import stratified_sample
from ai.evaluation.rag_eval import evaluate_golden
from ai.generation.llm import LLMResult
from ai.orchestration.config import RAGConfig
from ai.orchestration.factory import build_orchestrator
from ai.pipeline.indexing.indexer import index_passages
from ai.retrieval.store import InMemoryVectorStore
from tests.unit.fixtures import TEST, TRAIN

Q = "الرياض عاصمة المملكة العربية السعودية"


class TestCalibration(unittest.TestCase):
    def test_threshold_keeps_target_share_and_reports_rejection(self):
        ins = [0.5 + i / 100 for i in range(50)]; outs = [0.1 + i / 100 for i in range(30)]
        r = calibrate_threshold(ins, outs, 0.9)
        self.assertGreaterEqual(r["in_scope_pass_rate"], 0.9); self.assertEqual(r["out_of_scope_reject_rate"], 1.0)
        self.assertEqual(r["auroc"], 1.0); self.assertAlmostEqual(r["threshold"], 0.55)
        self.assertEqual(calibrate_threshold(ins, [], 0.9)["out_of_scope_reject_rate"], None)

    def test_overlapping_distributions_and_validation(self):
        r = calibrate_threshold([0.3, 0.4, 0.5, 0.6], [0.35, 0.45], 0.75)
        self.assertLess(r["out_of_scope_reject_rate"], 1.0); self.assertEqual(auroc([1], [1]), 0.5); self.assertIsNone(auroc([], [1]))
        for bad in (0, 1.5):
            with self.assertRaises(ValueError): calibrate_threshold([1.0], [], bad)
        with self.assertRaises(ValueError): calibrate_threshold([], [], 0.9)


class TestGolden(unittest.TestCase):
    def test_stratified_deterministic_covers_groups_and_order_independent(self):
        qs = [EvalQuery(f"q{i}", "x", ("p",), "train", d, c) for i in range(300)
              for d, c in [(["msa", "gulf", "maghrebi"][i % 3], ["simple", "multi_hop"][i % 2])]]
        a = stratified_sample(qs, 40); b = stratified_sample(list(reversed(qs)), 40)
        self.assertEqual([q.query_id for q in a], [q.query_id for q in b])
        self.assertEqual({(q.dialect, q.complexity) for q in a}, {(q.dialect, q.complexity) for q in qs})
        self.assertLessEqual(len(a), 40); self.assertEqual(stratified_sample(qs, 0), [])


class LLM:
    """Declines unanswerable questions; otherwise quotes the top passage (a perfectly grounded answer)."""
    def generate(self, system, user):
        import re
        if "قمر" in user.split("السؤال:")[-1]: return LLMResult("[[INSUFFICIENT_EVIDENCE]]", "m", {"total_tokens": 10}, .01)
        top = re.search(r'<passage id="S1"[^>]*>\n(.*?)\n</passage>', user, re.S).group(1)
        return LLMResult(f"{top} [S1].", "m", {"prompt_tokens": 600, "completion_tokens": 400, "total_tokens": 1000}, .01)


class TestFactoryAndRagEval(unittest.TestCase):
    def setUp(self):
        self.res = prepare({"train": TRAIN, "test": TEST}, "r"); self.emb, self.st = HashingEmbedder(128), InMemoryVectorStore()
        index_passages(self.res.passages, self.emb, self.st)

    def test_factory_modes_and_validation(self):
        for mode in ("dense", "hybrid"):
            o = build_orchestrator(self.emb, self.st, LLM(), self.res.passages, mode, top_k=3, config=RAGConfig(grounding_mode="strict"))
            r = o.answer(Q); self.assertEqual((r.status, r.sources[0].passage_id), ("answered", "p_b"))
        with self.assertRaises(ValueError): build_orchestrator(self.emb, self.st, LLM(), None, "hybrid")
        with self.assertRaises(ValueError): build_orchestrator(self.emb, self.st, LLM(), self.res.passages, "bogus")

    def test_golden_metrics_end_to_end(self):
        o = build_orchestrator(self.emb, self.st, LLM(), self.res.passages, "hybrid", top_k=3, config=RAGConfig(grounding_mode="strict"),
                               price_in_per_m=1.0, price_out_per_m=2.0)
        items = [{"type": "answerable", "query": Q, "gold": ["p_b"], "dialect": "msa"},
                 {"type": "answerable", "query": "بيروت عاصمة لبنان", "gold": ["p_c"], "dialect": "levantine"},
                 {"type": "answerable", "query": "!!!", "gold": ["p_a"], "dialect": "gulf"},
                 {"type": "unanswerable", "query": "كم عدد أقمار المشتري؟ قمر", "gold": [], "dialect": None}]
        m = evaluate_golden(o, items)
        self.assertEqual((m["n_answerable"], m["n_unanswerable"], m["errors"]), (3, 1, 1))     # '!!!' raises -> counted as an error
        self.assertEqual(m["answer_rate"], 2 / 3)
        self.assertEqual(m["gold_in_sources_rate"], 2 / 3); self.assertEqual(m["gold_cited_rate"], 1.0)    # of the 2 answered, both cite their gold
        self.assertEqual((m["correct_refusal_rate"], m["hallucinated_answer_rate"]), (1.0, 0.0))
        self.assertAlmostEqual(m["total_cost_usd"], 0.0014 + 0.0014); self.assertEqual(m["mean_grounding_score"], 1.0)                           # two answered calls (600*1+400*2)/1e6 each
        self.assertEqual(m["answer_rate_by_dialect"]["msa"], 1.0)
        with self.assertRaises(ValueError): evaluate_golden(o, [])


if __name__ == "__main__":
    unittest.main()

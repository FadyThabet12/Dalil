import json, tempfile, unittest
from pathlib import Path
from ai.contracts import EvalQuery, RetrievedPassage
from ai.dataset.prepare import prepare
from ai.embeddings.base import HashingEmbedder
from ai.evaluation.gate import check_gate
from ai.evaluation.generation import evaluate_generation
from ai.evaluation.runner import select_queries
from ai.generation.llm import LLMResult
from ai.orchestration.rag import RAGOrchestrator
from ai.pipeline.indexing.indexer import index_passages
from ai.reranking.cross_encoder import CrossEncoderReranker
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import InMemoryVectorStore, NumpyVectorStore
from mlops.tracking.tracker import log_run
from tests.unit.fixtures import TEST, TRAIN


class TestNumpyStore(unittest.TestCase):
    def test_matches_inmemory_ranking(self):
        res = prepare({"train": TRAIN, "test": TEST}, "r"); emb = HashingEmbedder(64)
        a, b = InMemoryVectorStore(), NumpyVectorStore()
        index_passages(res.passages, emb, a); index_passages(res.passages, emb, b)
        v = emb.encode(["بيروت عاصمة لبنان"])[0]
        ha, hb = a.search(v, 3), b.search(v, 3)
        self.assertEqual([h.passage_id for h in ha], [h.passage_id for h in hb])
        self.assertAlmostEqual(ha[0].score, hb[0].score, places=5)


class TestReranker(unittest.TestCase):
    def test_orders_by_score_stably(self):
        ps = [RetrievedPassage("a", "x", .9, 1), RetrievedPassage("b", "y", .8, 2), RetrievedPassage("c", "z", .7, 3)]
        rr = CrossEncoderReranker(predict=lambda pairs: [0.1, 0.9, 0.9])
        self.assertEqual([p.passage_id for p in rr.rerank("q", ps)], ["b", "c", "a"])
        self.assertEqual(rr.rerank("q", []), [])
        with self.assertRaises(ValueError): CrossEncoderReranker()


class TestRunnerIntegrity(unittest.TestCase):
    def test_test_split_locked(self):
        qs = [EvalQuery(f"t{i}", "q", ("p",), "train") for i in range(100)] + [EvalQuery("x", "q", ("p",), "test")]
        with self.assertRaises(PermissionError): select_queries(qs, "test")
        self.assertEqual(len(select_queries(qs, "test", final=True)), 1)
        dev = select_queries(qs, "dev")
        self.assertTrue(dev and all(q.split == "train" for q in dev))


class LLM:
    def __init__(self, f): self.f = f
    def generate(self, s, u): return LLMResult(self.f(u), "m", {"total_tokens": 10}, .01)


class TestGenerationEval(unittest.TestCase):
    def test_metrics(self):
        res = prepare({"train": TRAIN, "test": TEST}, "r"); emb, st = HashingEmbedder(128), InMemoryVectorStore()
        index_passages(res.passages, emb, st)
        # LLM that always cites S1 (the top hit) and an invented S9; declines when asked about 'قمر'.
        llm = LLM(lambda u: "[[INSUFFICIENT_EVIDENCE]]" if "قمر" in u.split("السؤال:")[-1] else "ج [S1] [S9]")
        rag = RAGOrchestrator(Retriever(emb, st, top_k=3), llm)
        qs = [EvalQuery("1", "الرياض عاصمة المملكة العربية السعودية", ("p_b",), "test"),
              EvalQuery("2", "بيروت عاصمة لبنان", ("p_zzz",), "test")]
        out = evaluate_generation(rag, qs, unanswerable=["قمر المشتري"])
        self.assertEqual(out["gold_cited_rate"], 0.5)             # only q1's top hit is its gold passage
        self.assertEqual(out["invalid_marker_rate"], 0.5)         # 2 of 4 markers were S9
        self.assertEqual(out["unanswerable_decline_rate"], 1.0)
        self.assertEqual(out["total_tokens"], 20)
        with self.assertRaises(ValueError): evaluate_generation(rag, [])


class TestGateAndTracker(unittest.TestCase):
    def test_gate_without_baseline_is_explicit_not_silent(self):
        ok, msgs = check_gate({"recall@5": .1}, "/nonexistent.json")
        self.assertTrue(ok); self.assertIn("NO BASELINE", msgs[0])

    def test_gate_regression_detected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "b.json"); p.write_text(json.dumps({"metrics": {"recall@5": 0.8, "mrr@5": 0.5}}))
            self.assertEqual(check_gate({"recall@5": 0.795, "mrr@5": 0.6}, p)[0], True)
            ok, msgs = check_gate({"recall@5": 0.7}, p)
            self.assertFalse(ok); self.assertEqual(len(msgs), 2)

    def test_tracker_fallback_writes_record(self):
        with tempfile.TemporaryDirectory() as d:
            r = log_run("t", {"model": "m"}, {"recall@5": .5}, out_dir=d, use_mlflow=False)
            files = list(Path(d).glob("t-*.json"))
            self.assertEqual(len(files), 1)
            self.assertEqual(json.loads(files[0].read_text())["params"], {"model": "m"})
            self.assertIn("git_commit", r)


if __name__ == "__main__":
    unittest.main()

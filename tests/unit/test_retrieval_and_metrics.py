import math, unittest
from ai.contracts import EvalQuery, RetrievedPassage
from ai.context.builder import ContextConfig, build_context
from ai.dataset.prepare import prepare
from ai.embeddings.base import HashingEmbedder
from ai.evaluation.retrieval_metrics import (evaluate_retrieval, mrr_at_k, ndcg_at_k,
                                             precision_at_k, recall_at_k)
from ai.pipeline.indexing.indexer import index_passages, validate_index
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import InMemoryVectorStore, point_id
from tests.unit.fixtures import TRAIN, TEST


class TestMetrics(unittest.TestCase):
    def test_values(self):
        ranked = ["a", "b", "c", "d"]
        self.assertEqual(recall_at_k(ranked, ["c", "z"], 3), 0.5)
        self.assertEqual(precision_at_k(ranked, ["b", "c"], 4), 0.5)
        self.assertEqual(precision_at_k(["a"], ["a"], 5), 0.2)       # divides by k
        self.assertEqual(mrr_at_k(ranked, ["c"], 5), 1 / 3)
        self.assertEqual(mrr_at_k(ranked, ["c"], 2), 0.0)
        self.assertAlmostEqual(ndcg_at_k(ranked, ["b"], 4), 1 / math.log2(3))
        self.assertEqual(ndcg_at_k(["a", "b"], ["a", "b"], 2), 1.0)
        self.assertEqual(ndcg_at_k(ranked, [], 3), 0.0)

    def test_aggregate(self):
        qs = [EvalQuery("1", "q1", ("a",), "t"), EvalQuery("2", "q2", ("b",), "t")]
        out = evaluate_retrieval(lambda q: ["a", "x"] if q == "q1" else ["x", "y"], qs, ks=(1, 2))
        self.assertEqual(out["recall@1"], 0.5)
        self.assertEqual(out["mrr@2"], 0.5)
        self.assertEqual(out["n_queries"], 2.0)


class TestIndexAndRetrieve(unittest.TestCase):
    def setUp(self):
        self.res = prepare({"train": TRAIN, "test": TEST}, "rev1")
        self.emb, self.store = HashingEmbedder(128), InMemoryVectorStore()
        self.manifest = index_passages(self.res.passages, self.emb, self.store, batch_size=2)

    def test_manifest_and_validation(self):
        self.assertEqual(self.manifest.passage_count, 3)
        self.assertEqual(self.manifest.embedding_dim, 128)
        self.assertEqual(validate_index(self.store, self.manifest), [])

    def test_reindex_is_idempotent(self):
        index_passages(self.res.passages, self.emb, self.store)
        self.assertEqual(self.store.count(), 3)

    def test_manifest_hash_is_stable(self):
        again = index_passages(list(reversed(self.res.passages)), self.emb, InMemoryVectorStore())
        self.assertEqual(again.content_hash, self.manifest.content_hash)

    def test_dimension_mismatch_detected(self):
        with self.assertRaises(ValueError):
            index_passages(self.res.passages, HashingEmbedder(64), self.store)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            index_passages(self.res.passages + self.res.passages[:1], self.emb, InMemoryVectorStore())

    def test_validate_detects_drift(self):
        self.store._rows.pop(point_id("p_a"))
        self.assertTrue(validate_index(self.store, self.manifest))

    def test_retrieval_ranks_and_topk(self):
        r = Retriever(self.emb, self.store, top_k=2)
        hits = r.retrieve("الرياض عاصمة المملكة العربية السعودية")
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0].passage_id, "p_b")
        self.assertEqual([h.rank for h in hits], [1, 2])
        self.assertGreaterEqual(hits[0].score, hits[1].score)
        self.assertEqual(hits[0].metadata["source_category"], "wikipedia")

    def test_min_score_filters(self):
        r = Retriever(self.emb, self.store, top_k=3, min_score=0.99)
        self.assertEqual([h.passage_id for h in r.retrieve("الرياض عاصمة المملكة العربية السعودية")], ["p_b"])

    def test_reranker_applied(self):
        class Rev:
            def rerank(self, q, ps): return list(reversed(ps))
        base = Retriever(self.emb, self.store, top_k=3).retrieve("بيروت")
        rr = Retriever(self.emb, self.store, top_k=3, reranker=Rev()).retrieve("بيروت")
        self.assertEqual([h.passage_id for h in rr], [h.passage_id for h in reversed(base)])
        self.assertEqual([h.rank for h in rr], [1, 2, 3])

    def test_empty_query_rejected(self):
        with self.assertRaises(ValueError):
            Retriever(self.emb, self.store).retrieve("  ")

    def test_eval_end_to_end_on_synthetic(self):
        r = Retriever(self.emb, self.store, top_k=5)
        out = evaluate_retrieval(lambda q: [h.passage_id for h in r.retrieve(q)],
                                 [EvalQuery("x", "بيروت عاصمة لبنان", ("p_c",), "test")], ks=(1,))
        self.assertEqual(out["recall@1"], 1.0)


class TestContext(unittest.TestCase):
    def P(self, i, t, s=0.9, r=None):
        return RetrievedPassage(i, t, s, r or 1)

    def test_dedup_budget_and_reranking(self):
        ps = [RetrievedPassage("a", "نص ا", .9, 1), RetrievedPassage("a", "نص ا", .8, 2),
              RetrievedPassage("b", "نَصٌّ ا", .7, 3), RetrievedPassage("c", "x" * 50, .6, 4),
              RetrievedPassage("d", "y" * 50, .5, 5)]
        b = build_context(ps, ContextConfig(max_chars=60, max_passages=5))
        self.assertEqual([p.passage_id for p in b.passages], ["a", "c"])
        self.assertEqual(b.dropped["b"], "duplicate_text")
        self.assertEqual(b.dropped["d"], "char_budget")
        self.assertEqual([p.rank for p in b.passages], [1, 2])

    def test_low_score_and_truncation_keep_id(self):
        ps = [RetrievedPassage("a", "z" * 100, .9, 1), RetrievedPassage("b", "w", .1, 2)]
        b = build_context(ps, ContextConfig(min_score=.5, max_chars_per_passage=10))
        self.assertEqual(len(b.passages[0].text), 10)
        self.assertEqual(b.passages[0].passage_id, "a")
        self.assertEqual(b.dropped, {"b": "low_score"})


if __name__ == "__main__":
    unittest.main()

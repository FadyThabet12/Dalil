import unittest
from ai.contracts import EvalQuery
from ai.dataset.prepare import prepare
from ai.embeddings.base import HashingEmbedder
from ai.evaluation.retrieval_metrics import evaluate_detailed, evaluate_retrieval, hit_rate_at_k
from ai.pipeline.encoding import check_bytes, looks_like_mojibake, try_repair
from ai.pipeline.indexing.indexer import index_passages, validate_index_deep
from ai.retrieval.bm25 import BM25Index, tokenize
from ai.retrieval.hybrid import HybridRetriever, rrf
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import InMemoryVectorStore, point_id
from tests.unit.fixtures import TEST, TRAIN, rec

AR = "القاهرة عاصمة مصر وأكبر مدنها"


class TestQueryNormalisation(unittest.TestCase):
    def test_query_is_normalised_like_passages(self):
        class Spy(HashingEmbedder):
            def encode(self, texts): self.seen = list(texts); return super().encode(texts)
        res = prepare({"train": TRAIN}, "r"); emb = Spy(64); st = InMemoryVectorStore()
        index_passages(res.passages, emb, st)
        Retriever(emb, st).retrieve("أَيْنَ القَاهِرَةُ؟ ٢٠٢٥ـ")
        self.assertEqual(emb.seen, ["اين القاهرة؟ 2025"])    # diacritics, tatweel, alef-variants, digits normalised

    def test_norm_can_be_disabled_and_encode_queries_hook_used(self):
        class Q(HashingEmbedder):
            used = False
            def encode_queries(self, texts): Q.used = True; return super().encode(texts)
        res = prepare({"train": TRAIN}, "r"); emb = Q(64); st = InMemoryVectorStore()
        index_passages(res.passages, emb, st)
        Retriever(emb, st, norm=None).retrieve("القاهرة"); self.assertTrue(Q.used)


class TestMetricsDetailed(unittest.TestCase):
    def test_hit_rate_and_breakdown_and_failures(self):
        qs = [EvalQuery("1", "a", ("x",), "t", "msa", "simple"), EvalQuery("2", "b", ("y",), "t", "gulf", "simple"),
              EvalQuery("3", "c", ("z",), "t", "gulf", "multi_hop")]
        run = {"a": ["x", "q"], "b": ["q", "y"], "c": ["q", "r"]}
        d = evaluate_detailed(lambda q: run[q], qs, ks=(1, 2))
        self.assertEqual(d["overall"]["hit_rate@2"], 2 / 3)
        self.assertEqual(d["overall"]["mrr@2"], (1 + 0.5 + 0) / 3)
        self.assertEqual(d["by_group"]["dialect"]["gulf"]["recall@2"], 0.5)
        self.assertEqual(d["by_group"]["dialect"]["msa"]["recall@1"], 1.0)
        self.assertEqual(d["n_failed"], 1); self.assertEqual(d["failures"][0]["query_id"], "3")
        self.assertEqual(d["failures"][0]["top1"], "q")
        self.assertEqual(hit_rate_at_k(["a"], ["a", "b"], 1), 1.0)
        # aggregate API unchanged + new key
        self.assertIn("hit_rate@1", evaluate_retrieval(lambda q: run[q], qs, ks=(1,)))


class TestBM25AndHybrid(unittest.TestCase):
    def setUp(self):
        recs = [rec(1, "p_cairo", "القاهرة عاصمة جمهورية مصر العربية وأكبر مدنها"),
                rec(2, "p_riyadh", "الرياض عاصمة المملكة العربية السعودية"),
                rec(3, "p_beirut", "بيروت عاصمة لبنان وأكبر مدنها"),
                rec(4, "p_tea", "الشاي مشروب شائع في العالم العربي")]
        self.res = prepare({"train": recs}, "r"); self.ps = {p.passage_id: p for p in self.res.passages}
        self.bm = BM25Index([p.passage_id for p in self.res.passages], [p.normalized_text for p in self.res.passages])
        self.emb, self.st = HashingEmbedder(128), InMemoryVectorStore()
        index_passages(self.res.passages, self.emb, self.st)

    def test_tokenize_and_stem(self):
        self.assertEqual(tokenize("أَلْقَاهِرَةُ و ب"), ["القاهرة"])      # single letters dropped, normalised
        self.assertEqual(tokenize("والقاهرة", light_stem=True), ["قاهرة"])
        self.assertEqual(tokenize("الم", light_stem=True), ["الم"])          # too short to strip

    def test_bm25_ranks_lexical_match_first_and_is_deterministic(self):
        r = self.bm.search("ما عاصمة لبنان", 3)
        self.assertEqual(r[0][0], "p_beirut"); self.assertEqual(r, self.bm.search("ما عاصمة لبنان", 3))
        self.assertEqual(self.bm.search("zzz", 3), [])
        with self.assertRaises(ValueError): BM25Index(["a"], [])

    def test_rrf_math_and_weights(self):
        out = dict(rrf([["a", "b"], ["b", "c"]], k=60))
        self.assertAlmostEqual(out["b"], 1 / 62 + 1 / 61); self.assertAlmostEqual(out["a"], 1 / 61)
        self.assertEqual(rrf([["a"], ["b"]], 60, weights=[1, 3])[0][0], "b")

    def test_hybrid_returns_ranked_passages_with_metadata_and_empty_query_error(self):
        h = HybridRetriever(Retriever(self.emb, self.st), self.bm, self.ps, top_k=2)
        out = h.retrieve("ما عاصمة لبنان")
        self.assertEqual(out[0].passage_id, "p_beirut"); self.assertEqual([o.rank for o in out], [1, 2])
        self.assertEqual(out[0].metadata["source_category"], "wikipedia")
        with self.assertRaises(ValueError): h.retrieve("  ")

    def test_hybrid_recovers_bm25_only_hit(self):
        class Blind:   # dense side returns nothing useful: BM25 must still supply the passage text
            def encode(self, t): return [[0.0] * 128 for _ in t]
        dense = Retriever(Blind(), InMemoryVectorStore(), top_k=1)
        dense.store.ensure_collection(128)
        h = HybridRetriever(dense, self.bm, self.ps, top_k=1)
        out = h.retrieve("عاصمة لبنان")
        self.assertEqual(out[0].passage_id, "p_beirut"); self.assertIn("لبنان", out[0].text)


class TestDeepValidation(unittest.TestCase):
    def setUp(self):
        filler = [rec(100 + i, f"p_f{i}", f"مقطع مختلف تمامًا رقم {i} عن موضوع {'أبجد هوز'[i % 8]}{i * 7}") for i in range(12)]
        self.res = prepare({"train": TRAIN + filler, "test": TEST}, "rev1"); self.emb = HashingEmbedder(128)
        self.st = InMemoryVectorStore(); self.m = index_passages(self.res.passages, self.emb, self.st)

    def deep(self, **kw): return validate_index_deep(self.st, self.m, passages=self.res.passages, embedder=self.emb, **kw)

    def test_clean_index_passes(self):
        o = self.deep(expected={"dataset_revision": "rev1", "embedding_model": self.emb.model_id}); self.assertEqual(o.errors, [])

    def test_wrong_expectations_and_model_detected(self):
        o = self.deep(expected={"dataset_revision": "OTHER"}); self.assertTrue(any("dataset_revision" in e for e in o.errors))
        o2 = validate_index_deep(self.st, self.m, passages=self.res.passages, embedder=HashingEmbedder(128, "other-model"))
        self.assertTrue(any("manifest model" in e for e in o2.errors))

    def test_corrupted_text_detected(self):
        row = self.st._rows[point_id("p_a")]; self.st._rows[point_id("p_a")] = (row[0], {**row[1], "text": "Ø§Ù„Ù‚Ø§Ù‡Ø±Ø©"})
        self.assertTrue(any("stored text differs" in e for e in self.deep().errors))

    def test_wrong_vector_detected(self):
        row = self.st._rows[point_id("p_c")]; self.st._rows[point_id("p_c")] = ([0.0] * 128, row[1])
        self.assertTrue(any("own vector does not retrieve" in e for e in self.deep(sample=100).errors))

    def test_missing_point_and_changed_corpus_detected(self):
        self.st._rows.pop(point_id("p_b"))
        errs = self.deep(sample=100).errors
        self.assertTrue(any("count" in e for e in errs)); self.assertTrue(any("missing from store" in e for e in errs))
        changed = prepare({"train": TRAIN + [rec(9, "p_new", "نص جديد")]}, "rev1").passages
        self.assertTrue(any("content hash" in e for e in validate_index_deep(self.st, self.m, passages=changed).errors))

    def test_old_index_without_new_payload_fields_warns_not_errors(self):
        for k, (v, p) in list(self.st._rows.items()):
            self.st._rows[k] = (v, {x: y for x, y in p.items() if x not in ("preprocessing_version", "embedding_model", "dataset_revision")})
        o = self.deep(sample=10); self.assertEqual(o.errors, []); self.assertEqual(len(o.warnings), 3)


class TestEncoding(unittest.TestCase):
    def test_detects_and_repairs_classic_mojibake(self):
        good = "السلام عليكم"
        bad2 = good.encode("utf-8").decode("latin-1")
        self.assertTrue(looks_like_mojibake(bad2)); self.assertEqual(try_repair(bad2), good)
        self.assertFalse(looks_like_mojibake(good)); self.assertFalse(looks_like_mojibake("plain english"))
        self.assertIsNone(try_repair("plain english"))

    def test_check_bytes(self):
        raw = "القاهرة".encode("utf-8")
        self.assertEqual(check_bytes(raw), {"bom": False, "utf8_valid": True, "has_arabic": True, "mojibake_suspect": False})
        self.assertTrue(check_bytes(b"\xef\xbb\xbf" + raw)["bom"])
        self.assertFalse(check_bytes("القاهرة".encode("cp1256"))["utf8_valid"])         # legacy Windows Arabic codepage
        self.assertTrue(check_bytes("القاهرة".encode("utf-8").decode("latin-1").encode("utf-8"))["mojibake_suspect"])

    def test_arabic_survives_the_whole_prepare_index_retrieve_path_unchanged(self):
        res = prepare({"train": [rec(1, "p", AR)]}, "r"); emb, st = HashingEmbedder(64), InMemoryVectorStore()
        index_passages(res.passages, emb, st)
        self.assertEqual(Retriever(emb, st).retrieve("القاهرة")[0].text, AR)


if __name__ == "__main__":
    unittest.main()

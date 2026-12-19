import unittest

from ai.chunking.chunkers import Chunker, chunk_corpus
from ai.chunking.config import PRESETS
from ai.embeddings.base import HashingEmbedder
from ai.evaluation.chunk_metrics import (chunk_stats, duplicate_parent_rate, latency_summary, length_bucket,
                                         paired_bootstrap, per_query, percentile)
from ai.pipeline.indexing.indexer import index_chunks, index_passages
from ai.retrieval.bm25 import BM25Index
from ai.retrieval.chunk_retriever import HybridParentRetriever, ParentAggregatingRetriever, aggregate_hits
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import InMemoryVectorStore, StoreHit
from tests.unit.test_chunking import CNT, SENT, embed, mk

EMB = HashingEmbedder(256)


def build(passages, name):
    ch = Chunker(PRESETS[name], CNT, embed)
    chunks, _ = chunk_corpus(passages, ch)
    st = InMemoryVectorStore()
    index_chunks(chunks, EMB, st)
    return chunks, st


class TestAggregation(unittest.TestCase):
    def test_aggregate_takes_max_per_parent_and_is_unique(self):
        hits = [StoreHit("A", 0.9, {"chunk_id": "a1"}), StoreHit("A", 0.8, {"chunk_id": "a2"}),
                StoreHit("B", 0.85, {"chunk_id": "b1"}), StoreHit("A", 0.95, {"chunk_id": "a3"})]
        agg = aggregate_hits(hits)
        self.assertEqual([(p, s, c) for p, s, c in agg], [("A", 0.95, "a3"), ("B", 0.85, "b1")])

    def test_ranking_has_unique_parents_and_widens_when_chunks_crowd(self):
        class Crowded:                       # top 12 raw hits are all chunks of parent A; other parents only appear deeper
            def search(self, vec, limit):
                rows = [StoreHit("A", 1.0 - i * 0.001, {"chunk_id": f"a{i}"}) for i in range(12)]
                rows += [StoreHit(p, 0.5 - j * 0.01, {"chunk_id": f"{p}1"}) for j, p in enumerate("BCDEF")]
                return rows[:limit]
        r = ParentAggregatingRetriever(EMB, Crowded(), top_k=5, fetch_k=5, max_fetch_k=100)
        rk = r.rank_parents("موضوع", 5)
        self.assertEqual(rk.parents, ["A", "B", "C", "D", "E"])
        self.assertEqual(len(rk.parents), len(set(rk.parents)))
        self.assertFalse(rk.short_list)
        self.assertGreater(rk.fetched, 5)                      # had to widen past the crowded top-5
        self.assertEqual(rk.raw_top_parents, ["A"] * 5)        # trace keeps the RAW duplicates for the duplicate-rate metric

    def test_short_list_flag_when_fewer_parents_exist(self):
        _, st = build([mk("a", SENT), mk("b", SENT + " مختلف تماما")], "S1")
        rk = ParentAggregatingRetriever(EMB, st, top_k=5).rank_parents("المدرسة", 5)
        self.assertTrue(rk.short_list)
        self.assertEqual(len(rk.parents), 2)

    def test_identity_chunking_matches_existing_retriever_exactly(self):
        ps = [mk(f"p{i}", f"{SENT} معلومة خاصة رقم {i} عن موضوع {i * 7}.") for i in range(12)]
        base_store = InMemoryVectorStore(); index_passages(ps, EMB, base_store)
        old = Retriever(EMB, base_store, top_k=5)
        _, st = build(ps, "A0")
        new = ParentAggregatingRetriever(EMB, st, top_k=5)
        for q in ("معلومة خاصة رقم 3", "موضوع 35", "المدرسة صباحا"):
            self.assertEqual([h.passage_id for h in old.retrieve(q)], new.retrieve_ids(q).parents)

    def test_hybrid_parent_with_chunk_level_bm25_maps_to_unique_parents(self):
        ps = [mk(f"p{i}", " ".join(f"{SENT} كلمةفريدة{i} رقم {j}." for j in range(8))) for i in range(5)]
        chunks, st = build(ps, "S1")
        cp = {c.chunk_id: c.passage_id for c in chunks}
        bmc = BM25Index([c.chunk_id for c in chunks], [c.normalized_text for c in chunks])
        hy = HybridParentRetriever(ParentAggregatingRetriever(EMB, st, top_k=5), bmc, cp, top_k=5, dense_k=5, sparse_k=5)
        out = hy.retrieve_ids("كلمةفريدة2")
        self.assertEqual(len(out.parents), len(set(out.parents)))
        self.assertEqual(out.parents[0], "p2")

    def test_hybrid_parent_with_passage_level_bm25(self):
        ps = [mk(f"p{i}", " ".join(f"{SENT} كلمةفريدة{i} رقم {j}." for j in range(8))) for i in range(5)]
        _, st = build(ps, "S1")
        bm = BM25Index([p.passage_id for p in ps], [p.normalized_text for p in ps])
        hy = HybridParentRetriever(ParentAggregatingRetriever(EMB, st, top_k=5), bm, None, top_k=5, dense_k=5, sparse_k=5)
        self.assertEqual(hy.retrieve_ids("كلمةفريدة4").parents[0], "p4")


class TestIndexChunks(unittest.TestCase):
    def test_payload_keeps_parent_id_and_traceability(self):
        ps = [mk("p", " ".join([SENT] * 20))]
        chunks, st = build(ps, "S1")
        rows = [p for _, p in st._rows.values()]
        self.assertEqual({r["passage_id"] for r in rows}, {"p"})
        self.assertEqual(len({r["chunk_id"] for r in rows}), len(chunks))
        self.assertTrue(all({"chunk_index", "total_chunks", "start_char", "end_char", "chunking_version", "text"} <= set(r) for r in rows))

    def test_rejects_duplicates_and_empty(self):
        chunks, _ = build([mk("p", SENT)], "A0")
        with self.assertRaises(ValueError):
            index_chunks(chunks + chunks, EMB, InMemoryVectorStore())
        with self.assertRaises(ValueError):
            index_chunks([], EMB, InMemoryVectorStore())


class TestMetricsHelpers(unittest.TestCase):
    def test_per_query_rejects_duplicate_parents(self):
        with self.assertRaises(ValueError):
            per_query(["a", "a", "b"], ["b"])
        r = per_query(["x", "g", "y"], ["g"], (1, 3, 5))
        self.assertEqual((r["recall@1"], r["recall@3"], r["mrr@3"]), (0.0, 1.0, 0.5))
        self.assertAlmostEqual(r["precision@5"], 0.2)

    def test_duplicate_parent_rate(self):
        d = duplicate_parent_rate([["a", "a", "b", "a", "c"], ["x", "y", "z", "w", "v"]], 5)
        self.assertAlmostEqual(d["slot_waste"], (2 / 5 + 0) / 2)
        self.assertAlmostEqual(d["pct_queries_with_duplicate"], 0.5)
        self.assertEqual(duplicate_parent_rate([])["slot_waste"], 0.0)

    def test_percentiles_and_latency(self):
        self.assertAlmostEqual(percentile([1, 2, 3, 4, 5], 50), 3)
        self.assertAlmostEqual(percentile([0, 10], 95), 9.5)
        s = latency_summary([0.001, 0.002, 0.003])
        self.assertAlmostEqual(s["mean_ms"], 2.0); self.assertAlmostEqual(s["p50_ms"], 2.0)

    def test_paired_bootstrap_deterministic_and_sane(self):
        base = [0.0] * 50 + [1.0] * 50
        other = [1.0] * 20 + [0.0] * 30 + [1.0] * 50
        a, b = paired_bootstrap(base, other, 500, seed=1), paired_bootstrap(base, other, 500, seed=1)
        self.assertEqual(a, b)
        self.assertAlmostEqual(a["mean_delta"], 0.2)
        self.assertLess(a["ci_low"], a["mean_delta"]); self.assertGreater(a["ci_high"], a["mean_delta"])
        z = paired_bootstrap([0.5] * 10, [0.5] * 10, 200)
        self.assertEqual((z["ci_low"], z["ci_high"]), (0.0, 0.0))
        with self.assertRaises(ValueError):
            paired_bootstrap([1], [1, 2])

    def test_chunk_stats_and_buckets(self):
        chunks, _ = build([mk("p", " ".join([SENT] * 25)), mk("q", SENT)], "S1")
        s = chunk_stats(chunks, 2, 128, 20)
        self.assertEqual(s["parents"], 2); self.assertGreater(s["avg_chunks_per_parent"], 1.0)
        self.assertEqual(s["pct_truncated"], 0.0); self.assertEqual(s["parents_split_into_multiple"], 1)
        self.assertEqual(length_bucket(100, 126), "<= 126"); self.assertEqual(length_bucket(200, 126), "127-252")
        self.assertEqual(length_bucket(900, 126), "> 252")


if __name__ == "__main__":
    unittest.main()

"""Live Qdrant integration tests. Skipped unless QDRANT_URL is set (e.g. QDRANT_URL=http://localhost:6333).
Uses SYNTHETIC data and the offline hashing embedder: this verifies the plumbing against a real Qdrant server,
NOT retrieval quality."""
from __future__ import annotations

import os
import unittest
import uuid

from ai.chunking.chunkers import Chunker, chunk_corpus
from ai.chunking.config import PRESETS
from ai.chunking.tokens import FakeTokenCounter
from ai.dataset.prepare import prepare
from ai.embeddings.base import HashingEmbedder
from ai.pipeline.indexing.indexer import index_chunks, index_passages, validate_index_deep
from ai.pipeline.indexing.promote import PromotionBlocked, QdrantAliases, promote, rollback
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import QdrantVectorStore
from tests.integration.synthetic_corpus import make_records

URL = os.getenv("QDRANT_URL")


@unittest.skipUnless(URL, "set QDRANT_URL to run live Qdrant tests")
class TestQdrantLive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.emb = HashingEmbedder(256)
        cls.passages = prepare(make_records(), "local-test").passages
        cls.names: list[str] = []

    @classmethod
    def tearDownClass(cls):
        from qdrant_client import QdrantClient
        c = QdrantClient(url=URL)
        for n in cls.names:
            if c.collection_exists(n):
                c.delete_collection(n)

    def store(self) -> QdrantVectorStore:
        name = f"itest_{uuid.uuid4().hex[:8]}"
        self.names.append(name)
        return QdrantVectorStore(URL, name)

    def test_index_validate_retrieve_and_idempotent_reindex(self):
        st = self.store()
        m = index_passages(self.passages, self.emb, st)
        self.assertEqual(st.count(), len(self.passages))
        out = validate_index_deep(st, m, passages=self.passages, embedder=self.emb)
        self.assertEqual(out.errors, [])
        index_passages(self.passages, self.emb, st)                        # re-index: same point ids, no duplicates
        self.assertEqual(st.count(), len(self.passages))
        hits = Retriever(self.emb, st, top_k=3).retrieve("ما هي عاصمة لبنان؟")
        self.assertTrue(hits and hits[0].text)
        self.assertEqual([h.rank for h in hits], list(range(1, len(hits) + 1)))

    def test_dimension_mismatch_is_refused(self):
        st = self.store()
        index_passages(self.passages, self.emb, st)
        with self.assertRaises(ValueError):
            st.ensure_collection(128)

    def test_chunk_index_uses_qdrant_valid_point_ids(self):
        st = self.store()
        ch = Chunker(PRESETS["S1"], FakeTokenCounter(), lambda t: t)
        chunks, _ = chunk_corpus(self.passages, ch)
        m = index_chunks(chunks, self.emb, st)
        self.assertEqual(st.count(), m.chunk_count)

    def test_alias_promote_and_rollback(self):
        a, b = self.store(), self.store()
        for s in (a, b):
            m = index_passages(self.passages, self.emb, s)
        ok = validate_index_deep(a, m, passages=self.passages, embedder=self.emb)
        al, alias = QdrantAliases(URL), f"live_{uuid.uuid4().hex[:6]}"
        r1 = promote(al, alias, a._name, ok, True, [])
        self.assertTrue(r1.changed); self.assertIsNone(r1.previous_collection)
        self.assertFalse(promote(al, alias, a._name, ok, True, []).changed)
        r2 = promote(al, alias, b._name, ok, True, [])
        self.assertEqual(r2.previous_collection, a._name)
        self.assertEqual(al.get_alias(alias), b._name)
        with self.assertRaises(PromotionBlocked):
            promote(al, alias, a._name, ok, False, ["gate"])
        self.assertEqual(al.get_alias(alias), b._name)                     # blocked promotion changed nothing
        rollback(al, alias, a._name)
        self.assertEqual(al.get_alias(alias), a._name)
        self.assertEqual(QdrantVectorStore(URL, alias).count(), len(self.passages))   # alias is queryable like a collection


if __name__ == "__main__":
    unittest.main()

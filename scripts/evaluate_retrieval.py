#!/usr/bin/env python
"""Offline retrieval evaluation on dev (default) or test (--final). Writes mlops/reports/*.json.
Compare models by running once per --embedder. Use --embedder hashing ONLY for smoke tests."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.retrieval_metrics import evaluate_retrieval
from ai.evaluation.runner import select_queries
from ai.pipeline.indexing.indexer import index_passages
from ai.pipeline.io import make_embedder, read_passages, read_queries
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import NumpyVectorStore
from mlops.tracking.tracker import log_run

ap = argparse.ArgumentParser()
ap.add_argument("--embedder", required=True)
ap.add_argument("--split", choices=["dev", "test"], default="dev")
ap.add_argument("--final", action="store_true", help="required for the test split")
ap.add_argument("--reranker", help="cross-encoder model id (optional)")
ap.add_argument("--top-k", type=int, default=10)
ap.add_argument("--passages", default="data/processed/passages.jsonl")
ap.add_argument("--queries", default="data/processed/queries.jsonl")
ap.add_argument("--out-dir", default="mlops/reports")
ap.add_argument("--no-mlflow", action="store_true")
a = ap.parse_args()

passages, queries = read_passages(args := a.passages), read_queries(a.queries)
qs = select_queries(queries, a.split, a.final)
emb, store = make_embedder(a.embedder), NumpyVectorStore()
manifest = index_passages(passages, emb, store)
rr = None
if a.reranker:
    from ai.reranking.cross_encoder import CrossEncoderReranker
    rr = CrossEncoderReranker(a.reranker)
ret = Retriever(emb, store, top_k=a.top_k, reranker=rr)
ks = tuple(k for k in (1, 3, 5, 10) if k <= a.top_k)
metrics = evaluate_retrieval(lambda q: [h.passage_id for h in ret.retrieve(q)], qs, ks)
params = {"embedder": a.embedder, "reranker": a.reranker, "split": a.split, "top_k": a.top_k,
          "dataset_revision": manifest.dataset_revision, "preprocessing_version": manifest.preprocessing_version,
          "corpus_passages": manifest.passage_count, "corpus_hash": manifest.content_hash}
rec = log_run("retrieval-eval", params, metrics, use_mlflow=not a.no_mlflow)
name = f"retrieval_{a.embedder.split('/')[-1]}{'_rerank' if rr else ''}_{a.split}"
Path(a.out_dir).mkdir(parents=True, exist_ok=True)
Path(a.out_dir, name + ".json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(rec, ensure_ascii=False, indent=2))

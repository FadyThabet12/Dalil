#!/usr/bin/env python
"""Offline retrieval evaluation. Dev split by default; the official test split needs --final.
Modes: dense | bm25 | hybrid (dense + BM25 + RRF). Every run gets a unique id and is NEVER overwritten
(a `*_latest.json` copy is kept only for the quality gate / DVC). Use --embedder hashing ONLY for smoke tests.

    python scripts/evaluate_retrieval.py --embedder <model> --mode dense
    python scripts/evaluate_retrieval.py --embedder <model> --mode hybrid --stem
    python scripts/evaluate_retrieval.py --embedder <model> --mode hybrid --reranker <cross-encoder>
"""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.retrieval_metrics import evaluate_detailed
from ai.evaluation.runner import select_queries
from ai.pipeline.indexing.indexer import index_passages
from ai.pipeline.io import make_embedder, read_passages, read_queries
from ai.retrieval.bm25 import BM25Index
from ai.retrieval.hybrid import HybridRetriever
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import NumpyVectorStore
from mlops.tracking.tracker import log_run

ap = argparse.ArgumentParser()
ap.add_argument("--embedder", required=True)
ap.add_argument("--mode", choices=["dense", "bm25", "hybrid"], default="dense")
ap.add_argument("--stem", action="store_true", help="BM25 light Arabic prefix stripping (measure before adopting)")
ap.add_argument("--split", choices=["dev", "test"], default="dev")
ap.add_argument("--final", action="store_true", help="required for the test split; use once, at the end")
ap.add_argument("--reranker", help="cross-encoder model id (optional)")
ap.add_argument("--rerank-candidates", type=int, default=20)
ap.add_argument("--top-k", type=int, default=10)
ap.add_argument("--dense-k", type=int, default=50); ap.add_argument("--sparse-k", type=int, default=50)
ap.add_argument("--rrf-k", type=int, default=60)
ap.add_argument("--no-normalize-query", action="store_true", help="reproduce the OLD behaviour (raw query) for A/B")
ap.add_argument("--passages", default="data/processed/passages.jsonl")
ap.add_argument("--queries", default="data/processed/queries.jsonl")
ap.add_argument("--out-dir", default="mlops/reports")
ap.add_argument("--no-mlflow", action="store_true")
ap.add_argument("--latest-path", help="also write the record to this FIXED path (DVC metrics / CI gate)")
a = ap.parse_args()

passages, queries = read_passages(a.passages), read_queries(a.queries)
qs = select_queries(queries, a.split, a.final)
emb, store = make_embedder(a.embedder), NumpyVectorStore()
manifest = index_passages(passages, emb, store)
rr = None
if a.reranker:
    from ai.reranking.cross_encoder import CrossEncoderReranker
    rr = CrossEncoderReranker(a.reranker)
kw = {"norm": None} if a.no_normalize_query else {}
dense = Retriever(emb, store, top_k=a.top_k, reranker=rr if a.mode == "dense" else None,
                  candidate_k=a.rerank_candidates if (rr and a.mode == "dense") else None, **kw)
bm = BM25Index([p.passage_id for p in passages], [p.normalized_text for p in passages], light_stem=a.stem)
by_id = {p.passage_id: p for p in passages}
if a.mode == "dense":
    run = lambda q: [h.passage_id for h in dense.retrieve(q)]
elif a.mode == "bm25":
    run = lambda q: [pid for pid, _ in bm.search(q, a.top_k)]
else:
    hy = HybridRetriever(dense, bm, by_id, top_k=a.top_k, dense_k=a.dense_k, sparse_k=a.sparse_k, rrf_k=a.rrf_k,
                         reranker=rr, rerank_candidates=a.rerank_candidates)
    run = lambda q: [h.passage_id for h in hy.retrieve(q)]

lat = []
def timed(q):
    t0 = time.perf_counter(); r = run(q); lat.append(time.perf_counter() - t0); return r

ks = tuple(k for k in (1, 3, 5, 10) if k <= a.top_k)
res = evaluate_detailed(timed, qs, ks)
metrics = {**res["overall"], "n_failed": float(res["n_failed"]), "mean_retrieval_latency_ms": 1000 * sum(lat) / len(lat)}
params = {"embedder": a.embedder, "mode": a.mode, "light_stem": a.stem, "reranker": a.reranker, "split": a.split,
          "top_k": a.top_k, "dense_k": a.dense_k, "sparse_k": a.sparse_k, "rrf_k": a.rrf_k,
          "query_normalised": not a.no_normalize_query, "dataset_revision": manifest.dataset_revision,
          "preprocessing_version": manifest.preprocessing_version, "corpus_passages": manifest.passage_count,
          "corpus_hash": manifest.content_hash}
rec = log_run("retrieval-eval", params, metrics, use_mlflow=not a.no_mlflow)
rec["by_group"] = res["by_group"]

exp_id = time.strftime("%Y%m%dT%H%M%S")
name = f"retrieval_{a.embedder.split('/')[-1]}_{a.mode}{'_stem' if a.stem else ''}{'_rerank' if rr else ''}_{a.split}"
out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
rec["experiment_id"] = f"{name}_{exp_id}"
(out / f"{rec['experiment_id']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
(out / f"{rec['experiment_id']}_failures.jsonl").write_text(
    "\n".join(json.dumps(f, ensure_ascii=False) for f in res["failures"]) + "\n", encoding="utf-8")
(out / f"{name}_latest.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
if a.latest_path:
    Path(a.latest_path).parent.mkdir(parents=True, exist_ok=True)
    Path(a.latest_path).write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"experiment_id": rec["experiment_id"], "metrics": metrics, "by_group": res["by_group"]},
                 ensure_ascii=False, indent=2))

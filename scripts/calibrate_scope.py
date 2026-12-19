#!/usr/bin/env python
"""Calibrate the out-of-scope gate from data. In-scope = dev queries; out-of-scope = curated questions (one per line).
Writes mlops/baselines/rag_config.json ONLY if enough out-of-scope examples exist, so the threshold is validated, not guessed.
    python scripts/calibrate_scope.py --embedder <model> --unanswerable data/evaluation/unanswerable.txt"""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.calibration import calibrate_threshold
from ai.evaluation.runner import select_queries
from ai.pipeline.indexing.indexer import index_passages
from ai.pipeline.io import make_embedder, read_passages, read_queries
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import NumpyVectorStore

ap = argparse.ArgumentParser()
ap.add_argument("--embedder", required=True)
ap.add_argument("--unanswerable", default="data/evaluation/unanswerable.txt")
ap.add_argument("--target-in-scope-pass", type=float, default=0.98)
ap.add_argument("--max-in-scope", type=int, default=1000)
ap.add_argument("--min-out", type=int, default=30)
ap.add_argument("--passages", default="data/processed/passages.jsonl"); ap.add_argument("--queries", default="data/processed/queries.jsonl")
ap.add_argument("--out", default="mlops/baselines/rag_config.json")
a = ap.parse_args()

passages = read_passages(a.passages); emb, st = make_embedder(a.embedder), NumpyVectorStore()
manifest = index_passages(passages, emb, st)
ret = Retriever(emb, st, top_k=1)
top1 = lambda q: ret.retrieve_with_signals(q)[1]["dense_top1"]
ins = [top1(q.query) for q in select_queries(read_queries(a.queries), "dev")[: a.max_in_scope]]
oos_path = Path(a.unanswerable)
oos_q = [l.strip() for l in oos_path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")] if oos_path.exists() else []
outs = [top1(q) for q in oos_q]
res = calibrate_threshold([s for s in ins if s is not None], [s for s in outs if s is not None], a.target_in_scope_pass)
print(json.dumps(res, indent=2))
if len(outs) < a.min_out:
    sys.exit(f"NOT WRITTEN: only {len(outs)} out-of-scope questions (< {a.min_out}). Add reviewed questions to {a.unanswerable}.")
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
Path(a.out).write_text(json.dumps({"config": {"min_dense_score": round(res["threshold"], 4)}, "provenance": {
    "embedder": a.embedder, "corpus_hash": manifest.content_hash, "dataset_revision": manifest.dataset_revision,
    "target_in_scope_pass": a.target_in_scope_pass, "metrics": res, "date": time.strftime("%Y-%m-%d")}}, indent=2), encoding="utf-8")
print("wrote", a.out, "(re-run after changing the embedding model or the corpus)")

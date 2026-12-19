#!/usr/bin/env python
"""End-to-end generation evaluation (REAL LLM calls: needs LLM_* env + Qdrant index).
Optional --unanswerable FILE: one out-of-corpus question per line (curate manually)."""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.generation import evaluate_generation
from ai.evaluation.runner import select_queries
from ai.generation.llm import LLMConfig, OpenAICompatibleClient
from ai.orchestration.rag import RAGOrchestrator
from ai.pipeline.io import make_embedder, read_queries
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import QdrantVectorStore
from mlops.tracking.tracker import log_run

ap = argparse.ArgumentParser()
ap.add_argument("--embedder", default=os.getenv("EMBEDDING_MODEL"))
ap.add_argument("--n", type=int, default=100, help="subsample size (cost control)")
ap.add_argument("--split", choices=["dev", "test"], default="dev"); ap.add_argument("--final", action="store_true")
ap.add_argument("--unanswerable"); ap.add_argument("--queries", default="data/processed/queries.jsonl")
ap.add_argument("--out", default="mlops/reports/generation_eval.json")
a = ap.parse_args()
qs = select_queries(read_queries(a.queries), a.split, a.final)[: a.n]
store = QdrantVectorStore(os.getenv("QDRANT_URL", "http://localhost:6333"), os.getenv("QDRANT_COLLECTION", "arabicragb_v1"))
cfg = LLMConfig.from_env()
rag = RAGOrchestrator(Retriever(make_embedder(a.embedder), store, top_k=5), OpenAICompatibleClient(cfg))
un = [l.strip() for l in Path(a.unanswerable).read_text(encoding="utf-8").splitlines() if l.strip()] if a.unanswerable else []
m = evaluate_generation(rag, qs, un)
rec = log_run("generation-eval", {**cfg.public_dict(), "embedder": a.embedder, "split": a.split, "n": len(qs),
                                  "prompt_version": "rag-ar-v1"}, m)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
Path(a.out).write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8"); print(json.dumps(rec, indent=2))

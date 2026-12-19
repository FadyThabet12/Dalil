#!/usr/bin/env python
"""Promote a freshly built Qdrant collection to production (alias switch) ONLY if it passes:
  1) deep index validation (counts, dims, revision, text round-trip, vector searchability)
  2) the retrieval quality gate against a committed, measured baseline
Rollback:  python scripts/promote_index.py --alias arabicragb_live --rollback-to <previous_collection>
"""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.gate import check_gate
from ai.pipeline.indexing.indexer import IndexManifest, validate_index_deep
from ai.pipeline.indexing.promote import PromotionBlocked, QdrantAliases, promote, rollback
from ai.pipeline.io import make_embedder, read_passages
from ai.retrieval.store import QdrantVectorStore

ap = argparse.ArgumentParser()
ap.add_argument("--alias", default="arabicragb_live")
ap.add_argument("--collection"); ap.add_argument("--rollback-to")
ap.add_argument("--passages", default="data/processed/passages.jsonl")
ap.add_argument("--manifest", default="data/processed/index_manifest.json")
ap.add_argument("--report", default="mlops/reports/retrieval_dev_latest.json")
ap.add_argument("--baseline", default="mlops/baselines/retrieval_baseline.json")
ap.add_argument("--allow-no-baseline", action="store_true", help="NOT for production: skips the quality gate")
ap.add_argument("--qdrant-url", default=os.getenv("QDRANT_URL", "http://localhost:6333"))
a = ap.parse_args()
key = os.getenv("QDRANT_API_KEY") or None
aliases = QdrantAliases(a.qdrant_url, key)

if a.rollback_to:
    rollback(aliases, a.alias, a.rollback_to); print(f"alias {a.alias} -> {a.rollback_to}"); sys.exit(0)
if not a.collection:
    sys.exit("--collection is required")

manifest = IndexManifest(**json.loads(Path(a.manifest).read_text(encoding="utf-8")))
store = QdrantVectorStore(a.qdrant_url, a.collection, key)
v = validate_index_deep(store, manifest, passages=read_passages(a.passages), embedder=make_embedder(manifest.embedding_model))
rep = json.loads(Path(a.report).read_text(encoding="utf-8"))
ok, msgs = check_gate(rep["metrics"], a.baseline)
if any(m.startswith("NO BASELINE") for m in msgs) and not a.allow_no_baseline:
    ok = False; msgs.append("production promotion requires a measured baseline (see mlops/baselines/README.md)")
print("validation warnings:", v.warnings)
try:
    r = promote(aliases, a.alias, a.collection, v, ok, msgs)
except PromotionBlocked as e:
    sys.exit(f"BLOCKED: {e}")
print(f"alias {r.alias}: {r.previous_collection} -> {r.new_collection} (changed={r.changed}). "
      f"Rollback: --rollback-to {r.previous_collection}")

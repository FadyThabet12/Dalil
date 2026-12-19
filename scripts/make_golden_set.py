#!/usr/bin/env python
"""Build the FIXED golden set from the DEV split (never test): stratified answerable queries + curated unanswerable ones.
    python scripts/make_golden_set.py --n 200 --unanswerable data/evaluation/unanswerable.txt"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.evaluation.golden import stratified_sample
from ai.evaluation.runner import select_queries
from ai.pipeline.io import read_queries

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=200); ap.add_argument("--queries", default="data/processed/queries.jsonl")
ap.add_argument("--unanswerable", default="data/evaluation/unanswerable.txt"); ap.add_argument("--out", default="data/evaluation/golden.jsonl")
a = ap.parse_args()
items = [{"type": "answerable", "query_id": q.query_id, "query": q.query, "gold": list(q.relevant_passage_ids),
          "dialect": q.dialect, "complexity": q.complexity} for q in stratified_sample(select_queries(read_queries(a.queries), "dev"), a.n)]
p = Path(a.unanswerable)
for l in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
    if l.strip() and not l.startswith("#"): items.append({"type": "unanswerable", "query": l.strip(), "gold": [], "dialect": None})
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
Path(a.out).write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n", encoding="utf-8")
print(f"{sum(i['type']=='answerable' for i in items)} answerable + {sum(i['type']=='unanswerable' for i in items)} unanswerable -> {a.out}")

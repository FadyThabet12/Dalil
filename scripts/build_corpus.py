#!/usr/bin/env python
"""python scripts/build_corpus.py --revision <SHA>            (needs internet + datasets)
   python scripts/build_corpus.py --from-jsonl DIR --revision local-test   (offline)"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.dataset.loader import load_from_hub, load_from_jsonl_dir
from ai.pipeline.build_corpus import build_corpus

ap = argparse.ArgumentParser()
ap.add_argument("--revision", required=True)
ap.add_argument("--from-jsonl")
ap.add_argument("--out", default="data/processed")
a = ap.parse_args()
recs = load_from_jsonl_dir(a.from_jsonl) if a.from_jsonl else load_from_hub(a.revision)
print(json.dumps(build_corpus(recs, a.revision, a.out), ensure_ascii=False, indent=2))

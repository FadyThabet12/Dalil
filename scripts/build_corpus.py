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
ap.add_argument("--no-gate", action="store_true", help="skip the data-validation gate (not for production)")
a = ap.parse_args()
recs = load_from_jsonl_dir(a.from_jsonl) if a.from_jsonl else load_from_hub(a.revision)
rep = build_corpus(recs, a.revision, a.out)
print(json.dumps(rep, ensure_ascii=False, indent=2))
from ai.pipeline.corpus_gate import check_corpus
problems = check_corpus(rep)
if problems and not a.no_gate:
    sys.exit("CORPUS GATE FAILED (nothing should be indexed): " + "; ".join(problems))

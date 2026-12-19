#!/usr/bin/env python
"""Look at the REAL data before indexing: sizes, split overlap, noise rates, what the cleaner would change, samples.
    python scripts/peek_dataset.py --revision 9427b6c04c6bb8c85e45cb32071cf6a7978280d2"""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.dataset.loader import DATASET_ID, load_from_hub
from ai.dataset.profile import profile

ap = argparse.ArgumentParser()
ap.add_argument("--revision", default=os.getenv("DATASET_REVISION"))
ap.add_argument("--samples", type=int, default=5); ap.add_argument("--out", default="data/processed/profile.json")
a = ap.parse_args()
if not a.revision: sys.exit("pass --revision <sha> or set DATASET_REVISION")
try:
    from datasets import get_dataset_config_names
    print("dataset configs:", get_dataset_config_names(DATASET_ID, revision=a.revision))
except Exception as e:
    print("could not list configs:", type(e).__name__)
rep = profile(load_from_hub(a.revision), a.samples)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in rep.items() if k != "samples"}, ensure_ascii=False, indent=2))
for s in rep["samples"]:
    print(f"\n--- {s['passage_id']} | {s['category']} | {s['chars']} chars | {s['title']}\n{s['text_start']}")
print("\nfull profile saved to", a.out)

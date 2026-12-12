#!/usr/bin/env python
"""RUN THIS ON A MACHINE WITH INTERNET. Prints what the dataset REALLY contains
(commit SHA, license, columns, splits, observed label values) so the team can pin
the revision and confirm assumptions in docs/ai/dataset-schema.md.

    pip install datasets huggingface_hub && python scripts/inspect_dataset.py
"""
from collections import Counter

from huggingface_hub import HfApi
from datasets import load_dataset

ID = "HeshamHaroon/ArabicRAGB"
info = HfApi().dataset_info(ID)
print("commit SHA (PIN THIS):", info.sha)
print("license metadata    :", getattr(info.card_data, "license", None) if info.card_data else None)
print("files               :", [s.rfilename for s in info.siblings])

ds = load_dataset(ID, revision=info.sha)
for split, d in ds.items():
    print(f"\n== {split}: {len(d)} rows; columns={d.column_names}")
    for col in ("query_dialect", "query_complexity", "source_category"):
        if col in d.column_names:
            print(f"  {col}:", dict(Counter(d[col])))
    ids = d["passage_id"]
    print("  unique passage_ids:", len(set(ids)), "| duplicate record ids:", len(d["id"]) - len(set(d["id"])))
print("\nExample record:", {k: (str(v)[:80]) for k, v in ds["train"][0].items()})

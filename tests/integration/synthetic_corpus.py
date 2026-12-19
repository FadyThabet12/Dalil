"""SYNTHETIC ArabicRAGB-shaped records for integration tests. NOT real dataset content and NOT a quality benchmark.

Writes <out>/train.jsonl and <out>/test.jsonl in the schema of the dataset card, so the real
`scripts/build_corpus.py --from-jsonl` and `scripts/index_corpus.py` can be exercised end to end offline.
"""
from __future__ import annotations

import json
from pathlib import Path

CAPITALS = [
    ("القاهرة", "مصر"), ("الرياض", "المملكة العربية السعودية"), ("بيروت", "لبنان"), ("عمّان", "الأردن"),
    ("الرباط", "المغرب"), ("تونس", "تونس"), ("دمشق", "سوريا"), ("بغداد", "العراق"), ("الخرطوم", "السودان"),
    ("مسقط", "سلطنة عمان"), ("أبوظبي", "الإمارات العربية المتحدة"), ("الدوحة", "قطر"), ("الكويت", "الكويت"),
    ("صنعاء", "اليمن"), ("طرابلس", "ليبيا"), ("الجزائر", "الجزائر"), ("المنامة", "البحرين"), ("نواكشوط", "موريتانيا"),
]
DIALECTS = ["msa", "egyptian", "gulf", "levantine", "maghrebi"]


def make_records() -> dict[str, list[dict]]:
    train, test = [], []
    for i, (city, country) in enumerate(CAPITALS):
        text = f"{city} هي عاصمة {country}، وهي من أهم المدن في المنطقة العربية وفيها مؤسسات الدولة الرئيسية."
        rec = {"id": f"syn_{i}", "query": f"ما هي عاصمة {country}؟", "query_dialect": DIALECTS[i % len(DIALECTS)],
               "query_complexity": "simple", "passage_id": f"syn_p{i}", "passage_title": f"{city} (مدينة)",
               "passage_text": text, "source_url": f"https://example.test/{i}", "source_category": "wikipedia"}
        (test if i % 4 == 3 else train).append(rec)
    return {"train": train, "test": test}


def write(out: str | Path) -> Path:
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for split, rows in make_records().items():
        (out / f"{split}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    import sys
    print(write(sys.argv[1] if len(sys.argv) > 1 else "synthetic_raw"))

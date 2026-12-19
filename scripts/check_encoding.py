#!/usr/bin/env python
"""Where does the mojibake come from? Checks, in order: the prepared files, then (optional) Qdrant payloads, then
(optional) a live API response, and prints facts. Nothing is modified.
    python scripts/check_encoding.py --passages data/processed/passages.jsonl --qdrant http://localhost:6333 --collection arabicragb_v1
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.pipeline.encoding import check_bytes, looks_like_mojibake

ap = argparse.ArgumentParser()
ap.add_argument("--passages", default="data/processed/passages.jsonl")
ap.add_argument("--qdrant"); ap.add_argument("--collection", default="arabicragb_v1")
a = ap.parse_args()

raw = Path(a.passages).read_bytes()
print("FILE", a.passages, check_bytes(raw))
bad = [json.loads(l)["passage_id"] for l in raw.decode("utf-8-sig").splitlines()
       if l.strip() and looks_like_mojibake(json.loads(l)["original_text"])]
print(f"  rows with mojibake-looking original_text: {len(bad)}", bad[:5])

if a.qdrant:
    from qdrant_client import QdrantClient
    c = QdrantClient(url=a.qdrant)
    info = c.get_collection(a.collection)
    print("QDRANT points_count:", info.points_count, "| indexed_vectors_count:", info.indexed_vectors_count,
          "| vector size:", info.config.params.vectors.size, "| status:", info.status)
    pts, _ = c.scroll(a.collection, limit=200, with_payload=True)
    qbad = [p.payload["passage_id"] for p in pts if looks_like_mojibake(p.payload.get("text", ""))]
    print(f"  sampled {len(pts)} payloads; mojibake-looking: {len(qbad)}", qbad[:5])
print("\nIf files/Qdrant are clean but your terminal shows 'Ø§Ù...': it is display/decoding only. In PowerShell run\n"
      "  [Console]::OutputEncoding=[Text.Encoding]::UTF8; $OutputEncoding=[Text.Encoding]::UTF8\n"
      "and, in Windows PowerShell 5.1, read API bodies as bytes: (Invoke-WebRequest ...).RawContentStream -> UTF8.GetString().")

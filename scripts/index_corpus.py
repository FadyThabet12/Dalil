#!/usr/bin/env python
"""Developer-controlled indexing of the FIXED corpus into Qdrant (never a user-facing action).
    python scripts/index_corpus.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"""
import argparse, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ai.pipeline.indexing.indexer import index_passages, validate_index
from ai.pipeline.io import make_embedder, read_passages
from ai.retrieval.store import QdrantVectorStore

ap = argparse.ArgumentParser()
ap.add_argument("--passages", default="data/processed/passages.jsonl")
ap.add_argument("--embedder", default=os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"))
ap.add_argument("--qdrant-url", default=os.getenv("QDRANT_URL", "http://localhost:6333"))
ap.add_argument("--collection", default=os.getenv("QDRANT_COLLECTION", "arabicragb_v1"))
ap.add_argument("--manifest", default="data/processed/index_manifest.json")
a = ap.parse_args()
if a.collection == "auto":   # versioned, immutable collection name; promote via alias afterwards
    import re
    pre = read_passages(a.passages)[0]
    a.collection = "arabicragb-%s-%s-%s" % (pre.dataset_revision[:8], re.sub(r"[^a-z0-9]+", "", a.embedder.split("/")[-1].lower())[:24], pre.preprocessing_version[-6:])
    print("collection:", a.collection)
store = QdrantVectorStore(a.qdrant_url, a.collection, os.getenv("QDRANT_API_KEY") or None)
m = index_passages(read_passages(a.passages), make_embedder(a.embedder), store)
problems = validate_index(store, m)
Path(a.manifest).write_text(json.dumps(m.to_dict(), indent=2), encoding="utf-8")
print(json.dumps(m.to_dict(), indent=2)); print("validation problems:", problems)
sys.exit(1 if problems else 0)

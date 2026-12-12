
#!/usr/bin/env python

"""Developer-controlled indexing of the fixed corpus into Qdrant."""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai.pipeline.indexing.indexer import index_passages, validate_index
from ai.pipeline.io import make_embedder, read_passages
from ai.retrieval.store import QdrantVectorStore


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--passages",
        default="data/processed/passages.jsonl",
    )
    parser.add_argument(
        "--embedder",
        default=os.getenv(
            "EMBEDDING_MODEL",
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        ),
    )
    parser.add_argument(
        "--qdrant-url",
        default=os.getenv("QDRANT_URL", "http://localhost:6333"),
    )
    parser.add_argument(
        "--collection",
        default=os.getenv("QDRANT_COLLECTION", "arabicragb_v1"),
    )
    parser.add_argument(
        "--manifest",
        default="data/processed/index_manifest.json",
    )

    args = parser.parse_args()

    passages_path = Path(args.passages)
    manifest_path = Path(args.manifest)

    if not passages_path.exists():
        raise FileNotFoundError(
            f"Passages file not found: {passages_path}"
        )

    print("Loading passages...")
    passages = read_passages(passages_path)
    print(f"Loaded passages: {len(passages)}")

    print("Loading embedding model...")
    embedder = make_embedder(args.embedder)

    print(f"Embedding model: {embedder.model_id}")
    print(f"Embedding dimension: {embedder.dim}")

    print("Connecting to Qdrant...")
    store = QdrantVectorStore(
        args.qdrant_url,
        args.collection,
        os.getenv("QDRANT_API_KEY") or None,
    )

    print("Starting indexing...")
    manifest = index_passages(
        passages,
        embedder,
        store,
    )

    print("Validating index...")
    problems = validate_index(store, manifest)

    if problems:
        print("Index validation failed:")
        for problem in problems:
            print("-", problem)
        return 1

    manifest_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    manifest_path.write_text(
        json.dumps(manifest.to_dict(), indent=2),
        encoding="utf-8",
    )

    print("\nIndexing completed successfully.")
    print(json.dumps(manifest.to_dict(), indent=2))
    print("Validation: PASSED")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"\nIndexing failed: {error}")
        sys.exit(1)

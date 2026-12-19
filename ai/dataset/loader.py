"""Load ArabicRAGB at a PINNED revision (requires `datasets`; not unit-tested offline)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

DATASET_ID = "HeshamHaroon/ArabicRAGB"


def load_from_hub(revision: str) -> dict[str, list[Mapping[str, Any]]]:
    if not revision or revision.lower() in {"main", "unpinned"}:
        raise ValueError("Pass an exact commit SHA; run scripts/inspect_dataset.py to get it.")
    from datasets import load_dataset  # lazy: heavy dependency

    ds = load_dataset(DATASET_ID, revision=revision)
    return {split: [dict(r) for r in ds[split]] for split in ds.keys()}


def load_from_jsonl_dir(path: str | Path) -> dict[str, list[Mapping[str, Any]]]:
    """Offline/test loader: <dir>/<split>.jsonl files."""
    out: dict[str, list[Mapping[str, Any]]] = {}
    for f in sorted(Path(path).glob("*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            out[f.stem] = [json.loads(line) for line in fh if line.strip()]
    return out

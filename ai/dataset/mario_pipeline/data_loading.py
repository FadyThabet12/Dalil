"""ArabicRAGB loader.

Separates the original query records from unique knowledge passages.
Preserves original IDs, fields, metadata, and split relationships.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Optional

from .config import (
    HF_DATASET_ID,
    HF_DATASET_CONFIG,
    PROCESSED_DIR,
)


REQUIRED_COLUMNS = {
    "id",
    "query",
    "query_dialect",
    "query_complexity",
    "passage_id",
    "passage_title",
    "passage_text",
    "source_url",
    "source_category",
    "split",
}


def _clean_optional(value):
    """Convert empty strings to None without changing non-empty values."""
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _validate_columns(dataset, split_name: str) -> None:
    actual = set(dataset.column_names)
    missing = REQUIRED_COLUMNS - actual

    if missing:
        raise ValueError(
            f"Unexpected ArabicRAGB schema in split '{split_name}'. "
            f"Missing columns: {sorted(missing)}. "
            f"Available columns: {sorted(actual)}"
        )


def _make_passage(row: dict) -> dict:
    """Create the knowledge-passage representation."""
    return {
        "id": str(row["passage_id"]),
        "text": row["passage_text"],
        "title": _clean_optional(row["passage_title"]),
        "source_url": _clean_optional(row["source_url"]),
        "source_category": _clean_optional(row["source_category"]),
        "language": "ar",
        "splits": [],
        "query_record_ids": [],
    }


def _merge_passage(existing: dict, incoming: dict) -> None:
    """Merge split/query references while detecting conflicting passage data."""
    for field in ("text", "title", "source_url", "source_category"):
        old_value = existing[field]
        new_value = incoming[field]

        if old_value is not None and new_value is not None:
            if old_value != new_value:
                raise ValueError(
                    f"Conflicting values for passage_id={existing['id']}, "
                    f"field='{field}'. Refusing to merge silently."
                )

        if old_value is None and new_value is not None:
            existing[field] = new_value


def load_arabicragb(
    dataset_id: Optional[str] = None,
    split: Optional[str] = None,
    config: Optional[str] = None,
) -> dict:
    """Load real ArabicRAGB data and separate passages from query records.

    Args:
        dataset_id: Hugging Face dataset ID.
        split: Optional split filter. None loads all available splits.
        config: Optional Hugging Face dataset configuration.

    Returns:
        {
            "passages": unique knowledge passages,
            "query_records": original query-passage records,
            "source_name": dataset ID,
            "used_fallback": False,
            "notes": loading information,
        }

    No synthetic fallback is used. Loading/schema errors are raised.
    """
    from datasets import load_dataset

    dataset_id = dataset_id or HF_DATASET_ID
    config = config or HF_DATASET_CONFIG

    load_kwargs = {"path": dataset_id}
    if config:
        load_kwargs["name"] = config

    loaded = load_dataset(**load_kwargs)

    if hasattr(loaded, "keys"):
        available_splits = list(loaded.keys())

        if split is not None:
            if split not in available_splits:
                raise ValueError(
                    f"Split '{split}' not found. "
                    f"Available splits: {available_splits}"
                )
            selected_splits = {split: loaded[split]}
        else:
            selected_splits = {
                name: loaded[name] for name in available_splits
            }
    else:
        selected_name = split or "train"
        selected_splits = {selected_name: loaded}

    passages_by_id = {}
    query_records = []
    notes = []

    for split_name, data in selected_splits.items():
        _validate_columns(data, split_name)

        notes.append(
            f"Loaded split '{split_name}': {len(data)} query records"
        )

        for row in data:
            row = dict(row)

            record_id = _clean_optional(row.get("id"))
            passage_id = _clean_optional(row.get("passage_id"))
            passage_text = row.get("passage_text")

            if record_id is None:
                raise ValueError(
                    f"Missing query record ID in split '{split_name}'."
                )

            if passage_id is None:
                raise ValueError(
                    f"Missing passage_id for record '{record_id}'."
                )

            if passage_text is None:
                raise ValueError(
                    f"Missing passage_text for record '{record_id}'."
                )

            if not isinstance(passage_text, str):
                raise TypeError(
                    f"passage_text must be a string for record '{record_id}'."
                )

            # Preserve every original field in the query record.
            query_record = {
                "id": record_id,
                "query": row["query"],
                "query_dialect": row["query_dialect"],
                "query_complexity": row["query_complexity"],
                "passage_id": str(passage_id),
                "passage_title": _clean_optional(row["passage_title"]),
                "source_url": _clean_optional(row["source_url"]),
                "source_category": _clean_optional(row["source_category"]),
                "split": row["split"],
                "raw_columns": row.copy(),
            }

            query_records.append(query_record)

            incoming_passage = _make_passage(row)
            pid = str(passage_id)

            if pid not in passages_by_id:
                passages_by_id[pid] = incoming_passage
            else:
                _merge_passage(
                    passages_by_id[pid],
                    incoming_passage,
                )

            passage = passages_by_id[pid]

            if split_name not in passage["splits"]:
                passage["splits"].append(split_name)

            if record_id not in passage["query_record_ids"]:
                passage["query_record_ids"].append(record_id)

    passages = list(passages_by_id.values())

    notes.extend([
        f"Unique passages: {len(passages)}",
        f"Total query records: {len(query_records)}",
        "Fallback disabled: only real Hugging Face data is accepted.",
    ])

    return {
        "passages": passages,
        "query_records": query_records,
        "source_name": dataset_id,
        "used_fallback": False,
        "notes": notes,
    }


def save_processed(
    passages: list[dict],
    query_records: list[dict],
    output_dir: str | Path | None = None,
) -> dict:
    """Save passages and query records to separate versioned files.

    Existing baseline files are not overwritten.
    """
    output_dir = Path(output_dir or PROCESSED_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    passage_jsonl = output_dir / "arabicragb_passages_v2.jsonl"
    passage_csv = output_dir / "arabicragb_passages_v2.csv"
    query_jsonl = output_dir / "arabicragb_queries_v2.jsonl"
    query_csv = output_dir / "arabicragb_queries_v2.csv"

    def write_jsonl(path: Path, records: list[dict]) -> None:
        with path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

    def write_csv(path: Path, records: list[dict]) -> None:
        if not records:
            path.write_text("", encoding="utf-8")
            return

        fieldnames = list(records[0].keys())

        with path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()

            for record in records:
                writer.writerow({
                    key: (
                        json.dumps(value, ensure_ascii=False)
                        if isinstance(value, (dict, list))
                        else value
                    )
                    for key, value in record.items()
                })

    write_jsonl(passage_jsonl, passages)
    write_csv(passage_csv, passages)
    write_jsonl(query_jsonl, query_records)
    write_csv(query_csv, query_records)

    return {
        "passages_jsonl": str(passage_jsonl),
        "passages_csv": str(passage_csv),
        "queries_jsonl": str(query_jsonl),
        "queries_csv": str(query_csv),
    }


def load_processed_jsonl(path: str | Path) -> list[dict]:
    """Read JSONL records."""
    records = []

    with Path(path).open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records

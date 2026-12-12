# ArabicRAGB schema (from the dataset card; verify with `scripts/inspect_dataset.py`)

| Field | Required by ADIP | Notes |
|---|---|---|
| id | yes | unique record id |
| query | yes | synthetic Arabic question grounded in the passage |
| passage_id | yes | one passage can appear in many records, so we deduplicate |
| passage_text | yes | original text, always preserved |
| query_dialect, query_complexity, passage_title, source_url, source_category | no | optional metadata |

Splits per card: train 10,530, test 2,633 (card figures, not re-verified). No dev split: ADIP carves a deterministic dev subset from train (`ai/dataset/splits.py`).

## Verified-from-card limitations
- Queries are synthetic; there are **no human relevance judgments**. Relevance = the record's own `passage_id`. Metrics measure "find the source passage", not human-judged relevance.
- No page numbers exist in the schema. The UI must never display any.
- Multi-hop queries are paired with one passage only, so recall for them is expected to be understated.
- The card spells the multi-hop label two ways (`multi_hop` / `Multi-hop`); we do not hard-code values.

## Still UNVERIFIED (must be confirmed on a networked machine)
1. Commit SHA to pin (`DATASET_REVISION`).
2. License: the card text provided did not state one.
3. Actual column dtypes, observed label values, duplicate/missing rates.

## Assumption to confirm as a team
The corpus index contains unique passages from **train + test** (a "fixed knowledge base"); evaluation queries come from test only. No model is trained, so there is no leakage, but the numbers are **not comparable** with the card's example, which indexes test passages only. Configurable via `corpus_splits`.

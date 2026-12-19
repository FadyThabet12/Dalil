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

## Verified on the team's machine (`scripts/inspect_dataset.py`, output pasted by the user)
- **Pinned commit:** `9427b6c04c6bb8c85e45cb32071cf6a7978280d2` · **License metadata:** `cc-by-sa-4.0` (attribution required; ShareAlike for adapted material).
- Repo files include `corpus/train-*.parquet`, `queries/{train,test}-*.parquet`, `unified_*.jsonl`. The default load used here exposes unified records with columns `id, query, query_dialect, query_complexity, passage_id, passage_title, passage_text, source_url, source_category, split`.
- **train:** 10,530 rows, 3,500 unique passage ids · **test:** 2,633 rows, 1,980 unique passage ids · 0 duplicate record ids.
- Dialect labels: gulf, maghrebi, msa, egyptian, levantine. Complexity labels: simple, moderate, complex, **multi_hop** (the card's "Multi-hop" spelling is only in its prose).
- Categories are ~97% `wikipedia` (train: wikipedia 10,235 · news 101 · healthcare 98 · government 49 · education 43 · international 4), so per-category metrics outside Wikipedia rest on very few queries. Test has only 131 levantine and 135 maghrebi queries, so dialect-level metrics there are noisy.
- Dialect labels are synthetic: an example labelled `gulf` ("متى حصلت موريتانيا على استقلالها؟") reads as plain MSA. Treat per-dialect numbers as indicative.
- **Passage noise:** one sampled passage starts with table/Wikidata residue (`(P2979) في ويكي بيانات") | | أيزو 3166-1 ...`). Run `python scripts/peek_dataset.py` to measure how common this is before tuning the cleaning rules.

## Still to check
1. Whether `corpus/` holds passages that no query references (distractors) or extra configs: `peek_dataset.py` prints the config names; your earlier index had 3,517 points, close to but not equal to train's 3,500 unique passages.
2. How many passage ids appear in both splits, and whether any id has different texts (reported by `peek_dataset.py`).

# Mario — Dataset Engineering & Arabic Preprocessing Handoff

## 1. Overview

This document describes the ArabicRAGB dataset preparation completed by Mario for the Dalil RAG project.

The dataset contains passages for embedding and indexing, plus queries linked to passages for retrieval and evaluation. Original text is preserved alongside cleaned and normalized text.

## 2. Dataset Summary

| Metric | Result |
|---|---:|
| Unique passages | 3,517 |
| Query records | 13,163 |
| Unresolved references | 0 |
| Invalid JSONL records | 0 |

## 3. Delivered Files

```text
data/processed/
├── arabicragb_passages_v3.jsonl
└── arabicragb_queries_v3.jsonl
```

## 4. Passage Schema

Fields:
`passage_id`, `original_text`, `cleaned_text`, `normalized_text`, `language`, `domain`, `source`, `title`, `char_count_original`, `char_count_cleaned`, `char_count_normalized`, `word_count_original`, `word_count_cleaned`, `word_count_normalized`, `steps_applied`, `is_empty`, `is_duplicate`, `source_url`, `source_category`, `splits`, `query_record_ids`.

Important: the passage identifier is `passage_id`, not `id`.

## 5. Query Schema

Fields:
`id`, `query`, `query_dialect`, `query_complexity`, `passage_id`, `passage_title`, `source_url`, `source_category`, `split`, `raw_columns`.

The `passage_id` field links each query to its corresponding passage.

## 6. Arabic Preprocessing Configuration

| Setting | Value |
|---|---|
| NORMALIZE_ALEF | True |
| NORMALIZE_YA | False |
| REMOVE_TATWEEL | True |
| NORMALIZE_DIACRITICS | False |
| CLEAN_WHITESPACE | True |
| PRESERVE_ORIGINAL | True |

Applied behavior:
- Alef variants are normalized.
- Tatweel is removed.
- Bidirectional and zero-width formatting marks are removed.
- Whitespace is cleaned.
- Diacritics are preserved.
- Ya normalization is disabled.
- Original text is preserved.

## 7. Embedding and Qdrant Integration

Use `normalized_text` as the embedding input and `passage_id` as the application-level identifier.

Qdrant point IDs must be a supported UUID or unsigned integer. If `passage_id` is a string, generate a deterministic UUID and preserve the original identifier in the payload.

Recommended payload fields:
`passage_id`, `title`, `text` (from `normalized_text`), `original_text`, `source_url`, `source_category`, `language`, `splits`, `query_record_ids`.

## 8. Validation Results

- 3,517 passage records.
- 13,163 query records.
- All JSONL records are valid.
- Passage identifiers are unique.
- No unresolved query-to-passage references.
- Original and normalized text fields are present.
- Query associations are consistent with passage metadata.
- Both JSONL files match their source files by SHA256 checksum.

Overall integrity validation: PASS.

## 9. Integration Notes

1. Use `normalized_text` for embeddings.
2. Preserve `original_text` in the vector database payload.
3. Use `passage_id` as the application-level identifier.
4. Keep query records separate from passage records.
5. Preserve `splits` and `query_record_ids`.
6. Document preprocessing configuration changes.
7. Keep the original dataset files unchanged.

## 10. Team Handoff

Prepared by: Mario
Role: Dataset Engineering & Arabic Preprocessing
Project: Dalil — Arabic RAG Project

Handoff sequence: Mario → Maher / Rony → Madonna → Fady

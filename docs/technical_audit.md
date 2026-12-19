# Technical audit

**Scope and honesty note.** This audit was done on the repository as delivered to the build sandbox, which had no internet, no
Qdrant, no LLM and no dataset. Findings about *your local runs* (3,517 points, 677 failed queries, `Ø§Ù…` text) come from your
messages and are marked **UNVERIFIED HERE**. No metric in this repository has been measured on ArabicRAGB.

## 1. Architecture (as implemented)
Offline: `build_corpus` (validate → normalise → dedupe by `passage_id`) → `index_corpus` (embed `normalized_text`, store
`original_text` in the Qdrant payload, deterministic UUIDv5 point ids) → `index_manifest.json`.
Online: question → **normalise** → embed → Qdrant top-K (optional rerank) → `build_context` → prompt (aliases S1..Sn) → LLM →
`validate_citations` → persist. Contracts: `PreparedPassage` (offline), `RetrievedPassage` (online, field `.text`).

## 2. Items from the audit brief, checked against the code
| Brief item | Finding |
|---|---|
| A. PreparedPassage vs RetrievedPassage | **Consistent.** Offline code uses `original_text`/`normalized_text`; every online stage (retriever → reranker → context builder → prompt → orchestrator → backend) handles `RetrievedPassage.text`. No mismatch found in this copy. If your copy errors here, it has diverged: diff it against the zip. |
| B. Context builder `seen_ids`/`seen_text` | **Initialised before use** (builder.py). Duplicate-id, duplicate-text, score, max-passages and char-budget branches are unit-tested. Note: duplicate detection compares *normalised* text, so passages differing only in diacritics count as duplicates (intended). |
| C. `BuiltPrompt` | Fields `system, user, alias_to_passage_id, injection_flagged_ids` match the single constructor call and all consumers. Alias number == source rank is tested (backend/tests). |
| D. Mojibake `Ø§Ù…` | **UNVERIFIED HERE; see §4.** |
| E. Indexer | Embeds `normalized_text`, stores `original_text`, deterministic ids, dimension checked, batching tested, re-index idempotent (tests). Payload previously lacked `preprocessing_version` / `embedding_model` → **added** (old indexes still work; deep validation reports those as warnings). |
| F. `validate_index` | **Was incomplete** (count + dim only). **Fixed:** `validate_index_deep` adds expected revision/preprocessing/model/content-hash checks, text round-trip (detects encoding corruption), and a vector-searchability probe (a passage's own embedding must retrieve it in the top 3). 8 tests incl. corrupted text, wrong vector, missing point, changed corpus. |

## 3. Bugs found and fixed
1. **Query/passage text-space mismatch (retrieval quality).** Passages were embedded after Arabic normalisation but queries were embedded raw, so diacritics, tatweel, alef variants and Arabic-Indic digits in a query changed its embedding relative to the index. `Retriever` now normalises queries with the same `NormalizationConfig`. *Expected* to help, *not measured*: A/B it with `--no-normalize-query`.
2. **No query-side embedding hook.** Models that need different query/passage prefixes (e5-style) could not be used correctly. `SentenceTransformerEmbedder(query_prefix=, passage_prefix=)` + `encode_queries` now supported; `Retriever` uses it when present. Check each model card for the right prefixes.
3. **Evaluation gaps.** Added Hit Rate@K, per-dialect / per-complexity metrics, failed-query capture (gold rank, top-1, length), mean retrieval latency, and unique never-overwritten experiment files.
4. **Missing sparse/hybrid retrieval.** Added pure-Python BM25 (optional light prefix stemming, off by default) and RRF hybrid retrieval, selectable in the eval script.

## 4. Things that are NOT bugs (or cannot be judged from here)
- **`indexed_vectors_count: 0` with `points_count: 3517`, status green.** Qdrant only builds an HNSW index once a segment's vectors exceed its `indexing_threshold` (on the order of tens of MB). 3,517 vectors of dimension 384 are about 5 MB, so Qdrant serves them by exact full scan: results are *exact* and fast at this size. It is expected, not corruption. Confirm searchability with `validate_index_deep` (sample probe), or by querying a stored passage's own text.
- **Mojibake `Ø§Ù…`.** Classic signature of UTF-8 bytes decoded as cp1252/latin-1. Python code here reads/writes UTF-8 explicitly. The likeliest sources on Windows are the console code page or **Windows PowerShell 5.1 decoding a JSON response that has no `charset` as Latin-1** (FastAPI sends `application/json`). Run `python scripts/check_encoding.py --passages ... --qdrant ... --collection arabicragb_v1`: if files and Qdrant payloads are clean, the data is fine and only the display/decoding is wrong. If a stored payload is corrupt, `validate_index_deep` flags it; re-index only then.
- **677 failed queries / 53 Maghrebi failures.** Not reproducible here. Re-run with the new script: failures are written with gold rank and top-1 so you can see whether gold was ranked 11th (a ranking problem) or absent (vocabulary/embedding problem).

## 5. Structural limits of the benchmark (affects the ">95%" goal)
- **Precision@K is capped at 1/K** when each query has one relevant passage (P@5 ≤ 0.20, P@10 ≤ 0.10). It cannot exceed 95% by construction; report it but do not target it.
- Relevance is the record's own passage (synthetic). Other passages may legitimately answer the same query and are counted as misses, which depresses every retrieval metric. Multi-hop queries have a single gold passage.
- Retrieval Recall@K is the metric most likely to approach 95% at K=10; MRR/NDCG@10 depend on ranking quality and may not.
- Generation metrics (faithfulness, answer correctness, answer relevance, hallucination) require an LLM judge or human review; no such run exists yet, and the deterministic checks (gold cited, invalid-citation rate, decline rate) are weaker proxies.

## 6. Not implemented yet / open
Dialect query rewriting (MSA) experiment; cross-encoder reranker evaluation; embedding-model comparison; token-based context budgets (currently characters); hybrid retrieval is **not wired into the backend** (the backend container uses dense retrieval only; adopt hybrid after an experiment shows a gain, then load the BM25 index at startup); Qdrant-native sparse vectors; caching; generation-quality evaluation with a judge; integration/E2E tests against real PostgreSQL/Qdrant; security items in `docs/security/security-review.md`.

## 7. Recommended experiment order (change one thing at a time)
1. Baseline = dense, raw query (`--no-normalize-query`). 2. Dense + normalised query. 3. Embedding models (MiniLM, BGE-M3, multilingual-e5 with correct prefixes). 4. BM25 alone, then hybrid (RRF `k`, dense/sparse depth, `--stem`). 5. Reranker candidates 20/50. 6. Failure analysis by dialect/complexity, then targeted fixes. 7. Only then context size and prompt variants with the LLM.

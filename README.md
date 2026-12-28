<p align="center">
  <img src="docs/assets/banner.svg" alt="Dalil: Arabic grounded RAG assistant" width="100%">
</p>

<h1 align="center">Dalil · دليل</h1>

<p align="center">
  An Arabic Retrieval-Augmented Generation assistant that answers only from a fixed dataset,<br>
  shows the passage behind every claim, and says "this is outside my data" instead of guessing.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB" alt="React">
  <img src="https://img.shields.io/badge/Qdrant-DC244C?logo=qdrant&logoColor=white" alt="Qdrant">
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Data-CC%20BY--SA%204.0-7C3AED" alt="Dataset license CC BY-SA 4.0">
  <img src="https://img.shields.io/badge/Language-Arabic-059669" alt="Arabic">
  <img src="https://img.shields.io/badge/Status-pre--evaluation-F59E0B" alt="Status: pre-evaluation">
</p>

## Table of Contents

[Overview](#overview) · [Project Status](#project-status) · [Key Features](#key-features) · [System Architecture](#system-architecture) · [Dataset and Preprocessing](#dataset-and-preprocessing) · [Technology Stack](#technology-stack) · [Quick Start](#quick-start) · [Configuration](#configuration) · [API Reference](#api-reference) · [Evaluation](#evaluation) · [Verified Behaviours](#verified-behaviours) · [Testing](#testing) · [MLOps and CI/CD](#mlops-and-cicd) · [Security and Reliability](#security-and-reliability) · [Project Structure](#project-structure) · [Design Decisions](#design-decisions) · [Known Limitations](#known-limitations) · [Roadmap](#roadmap) · [Documentation](#documentation) · [Attribution and License](#attribution-and-license)

## Overview

Arabic RAG systems often **answer confidently from nothing**: the retriever returns loosely related text, the model fills the gaps, and the reader cannot tell what is true. Dialects, mixed diacritics and noisy web text make this worse.

**Dalil** (دليل, "guide") is built to avoid that. A user opens one page, asks a question in Modern Standard Arabic or a dialect, and receives an answer grounded in passages from the fixed **ArabicRAGB** dataset, with the sources displayed next to it. When the data cannot answer, Dalil refuses clearly, and for out-of-scope questions it does so **without calling the LLM**.

| | |
|---|---|
| **Knowledge source** | The ArabicRAGB dataset only, pinned to one commit. No user uploads. |
| **Access** | No login and no accounts. Abuse protection is rate limiting, guardrails and length limits. |
| **Interface** | A single Arabic right-to-left web page with light and dark themes, plus a JSON API. |
| **Answers** | Cited with `S1`, `S2`, … markers that open the exact source passage. |
| **Honesty rule** | Unsupported or out-of-scope questions get an explicit refusal status, never an invented answer. |

The project was built in stages: corpus preparation and validation, retrieval, guarded generation, evaluation tooling, then release automation and the web interface.

## Project Status

> [!NOTE]
> **Pre-evaluation.** The implementation and its unit tests exist, but **retrieval and answer quality have not been measured on ArabicRAGB yet**. Every number in the results table must come from a real run saved under `mlops/reports/`. [`STATUS.md`](STATUS.md) is the authoritative list of what is verified and what is only written.

| Area | State |
|---|---|
| Corpus cleaning, validation, data gate, versioning | Implemented, unit-tested on synthetic data, tuned on samples of the real data |
| Retrieval (dense, BM25, hybrid), scope gate, citations, grounding check, guardrails, cache, tracer | Implemented, unit-tested |
| Chunking (sentence-aware, token-based) with a measured adoption gate | Implemented, **opt-in**, not yet measured on the real data |
| Index validation and alias-based promotion with rollback | Implemented, unit-tested |
| Web page, Docker Compose, CI/CD workflows, monitoring configs | Written; first full runs pending |
| Retrieval quality, faithfulness, abstention accuracy | **Not measured yet** |

## Key Features

| Area | Feature | Detail |
|---|---|---|
| Language | Arabic and dialect questions | Queries are normalized exactly like the indexed passages; dialect words are never rewritten. |
| Retrieval | Hybrid search | Multilingual embeddings in Qdrant plus BM25, fused with Reciprocal Rank Fusion. `dense` mode is one setting away. |
| Retrieval | Chunking (opt-in) | Sentence-aware chunks measured in model tokens, aggregated by parent passage, with matched-passage context windows. |
| Scope | Out-of-scope gate | A weak semantic match plus weak word overlap means "outside my data". The threshold is calibrated from data. |
| Generation | Strict Arabic prompt | Passages are escaped, treated as untrusted, and referenced as `S1..Sn`, never by raw ids. |
| Verification | Citation enforcement | Invented markers are stripped; an answer with no valid citation is refused. |
| Verification | Grounding check | Each sentence must be supported by the passages it cites, and every number must occur in them. |
| Safety | Guardrails | PII masking, prompt-injection blocking, per-IP rate limiting, length limits. |
| Performance | Answer cache | The key includes index, prompt and policy versions, so stale answers are never served after a change. |
| Operations | Tracer and metrics | Per-request latency, tokens and cost. Question text is never logged. |
| Release | Quality gates | A bad corpus fails the build; a new index goes live only after validation and a quality gate. |

## System Architecture

```mermaid
flowchart TD
    A([Arabic question]) --> B[Guardrails<br/>PII mask · injection · rate limit]
    B --> C{Cache hit?}
    C -- yes --> Z([Cached answer])
    C -- no --> D[Normalize query<br/>same as passages]
    D --> E[Hybrid retrieval<br/>Qdrant dense + BM25 + RRF]
    E --> R[Reranker<br/>optional]
    R --> F{Scope gate<br/>relevant enough?}
    F -- no --> G([Out of scope<br/>no LLM call])
    F -- yes --> H[LLM generation<br/>sources as S1..Sn]
    H --> I[Citation enforcer<br/>+ grounding check]
    I --> J[Tracer + cache store]
    J --> K([Answer + sources])

    style A fill:#4f46e5,stroke:#818cf8,color:#fff
    style G fill:#b45309,stroke:#fbbf24,color:#fff
    style K fill:#047857,stroke:#34d399,color:#fff
    style F fill:#7c3aed,stroke:#c4b5fd,color:#fff
```

| Stage | What happens | Code |
|---|---|---|
| Corpus preparation | Clean, validate and version passages before embedding. A data gate can fail the build. | `ai/preprocessing/`, `ai/dataset/`, `ai/pipeline/` |
| Guardrails | Mask PII, block injection, validate length, rate limit. | `ai/guardrails/`, `backend/app/security/` |
| Retrieval | Dense search, BM25, RRF fusion, optional reranker, optional chunk aggregation. | `ai/retrieval/`, `ai/reranking/`, `ai/chunking/` |
| Scope gate | Refuse when relevance shows the data cannot support an answer. | `ai/orchestration/rag.py` |
| Generation | Prompt `rag-ar-v2`, swappable OpenAI-compatible LLM. | `ai/prompts/`, `ai/generation/llm.py` |
| Verification | Map `S#` to real passage ids, strip invented citations, remove unsupported sentences. | `ai/generation/citations.py`, `grounding.py` |
| Observability | Spans, tokens, cost, Prometheus metrics. | `ai/observability/`, `backend/app/core/metrics.py` |
| Release | Index validation, quality gate, alias promotion and rollback. | `ai/pipeline/indexing/`, `scripts/promote_index.py` |

The architecture follows the project's C4 diagrams; the box-by-box mapping is in [`docs/architecture/c4-mapping.md`](docs/architecture/c4-mapping.md).

### Answer statuses

| Status | Meaning | Sources shown |
|---|---|---|
| `answered` | The answer is supported by cited passages. | yes |
| `out_of_scope` | The data cannot answer this question. | no |
| `insufficient_evidence` | An answer was attempted but could not be verified. | no |
| `unsafe` | A prompt-injection style request, not processed. | no |

The seven layers behind these statuses are described in [`docs/hallucination-and-scope.md`](docs/hallucination-and-scope.md).

## Dataset and Preprocessing

**Dataset:** [ArabicRAGB](https://huggingface.co/datasets/HeshamHaroon/ArabicRAGB), pinned to commit `9427b6c04c6bb8c85e45cb32071cf6a7978280d2`, license CC BY-SA 4.0 (per its Hugging Face metadata).

| Property | Value |
|---|---|
| Records | 13,163 query-passage pairs: train 10,530, test 2,633 |
| Unique passages | 3,517 in total: 3,500 referenced by train, 1,980 by test, 1,963 shared, 17 only in test |
| Dialect labels | MSA, Egyptian, Gulf, Levantine, Maghrebi (test has only 131 Levantine and 135 Maghrebi queries) |
| Passage length | Median 2,392 characters, p90 2,689, max 61,532; 202 passages exceed 3,000 |
| Source categories | About 97% Wikipedia |
| Conflicting duplicates | 0 passage ids with different texts |

### What the real data looked like, and what was done

| Finding | Action |
|---|---|
| About 29% of passages contain table residue (`\|`), 5.4% mention Wikidata, 3.4% contain URLs | Cleaning rules for pipe rows, Wikidata ids and link residue; URLs are removed only from the embedded text. |
| An HTML-to-markdown conversion swallowed real sentence text inside footnote links such as `[\[26\]]( text")` | A rule removes the wrapper and **keeps the text**; tested on snippets copied from the data. |
| Some passages are reference lists, not prose | Flagged `reference_list` in the report, never silently dropped. |
| Median passage is about 2,400 characters but the default embedder reads about 128 tokens | A token-based chunking experiment is implemented behind an adoption gate (see [Evaluation](#evaluation)). |
| Labels are synthetic: one gold passage per query | Recall and MRR are primary; Precision@K is capped at 1/K and is reported, not targeted. |
| No official dev split | A deterministic dev subset is carved from train; the test split is used once, with `--final`. |

### Three text versions per passage

| Version | Used for |
|---|---|
| `original_text` | Exactly as in the dataset. Never modified. |
| `clean_text` | Markup, reference markers, control characters and mojibake removed; diacritics and dialect words untouched. Shown to users and the LLM. |
| `normalized_text` | `clean_text` without URLs and emails, then Arabic normalization. This is what gets embedded. |

The corpus build writes `passages.jsonl`, `queries.jsonl`, `report.json` and `excluded.jsonl`. Every passage records its preprocessing version, so a changed configuration is detectable. `scripts/check_encoding.py` separates display problems from stored mojibake such as `Ø§Ù…`.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Uvicorn. Stateless: no database, no accounts. |
| Frontend | React, TypeScript, Vite, Tailwind CSS. Arabic RTL single page, light and dark themes. |
| Retrieval and AI | `paraphrase-multilingual-MiniLM-L12-v2` (default embedder), BGE-M3 and e5 (to be compared), BM25 with RRF, optional cross-encoder reranker, any OpenAI-compatible LLM. |
| Data and infrastructure | Qdrant, Docker, Docker Compose. |
| MLOps | DVC, MLflow, GitHub Actions, Prometheus, Grafana. |
| Testing | `unittest` / `pytest` (core and backend), Vitest (frontend). |

> The earlier accounts mode (login, conversations, PostgreSQL) is kept in `backend/app/legacy_main.py` and is **not** served by default.

## Quick Start

**Prerequisites:** Python 3.11+, Docker Desktop, Node.js 22 (frontend development only), and an OpenAI-compatible LLM API key.

### 1. Install

```bash
git clone https://github.com/FadyThabet12/Dalil.git
cd Dalil
python -m venv .venv
```

| Windows (PowerShell) | Linux / macOS |
|---|---|
| `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| `pip install -e ".[ml,public,dev]"` | `pip install -e ".[ml,public,dev]"` |
| `Copy-Item .env.example .env` | `cp .env.example .env` |

### 2. Configure

Edit `.env`: set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`. The dataset commit is already pinned in `.env.example` and `params.yaml`; `python scripts/inspect_dataset.py` prints the revision and license if you want to re-check it.

### 3. Build and index the corpus (once per dataset revision)

```bash
docker compose config
docker compose up -d qdrant
docker compose --profile init run --rm indexer
```

This downloads the pinned dataset, cleans and validates it (the data gate can stop the build), embeds the passages into Qdrant and writes `data/processed/index_manifest.json`. The first run is slow because the embedding model is downloaded.

### 4. Run the application

```bash
docker compose up --build -d backend frontend
curl http://localhost:8000/api/v1/ready
```

| Service | URL |
|---|---|
| Web app | `http://localhost:8080` |
| Backend API | `http://localhost:8000` |
| Swagger docs | `http://localhost:8000/docs` (disabled when `ENVIRONMENT=production`) |

`"status": "ready"` means the index is available; otherwise the `checks` field explains why.

### 5. Calibrate the out-of-scope gate (recommended)

The relevance threshold depends on the embedding model, so it is **calibrated from data, never guessed**. Until this step the gate is off and `/ready` reports `scope_gate: uncalibrated`.

```powershell
# review the starter list, remove anything the corpus CAN answer, extend to 30+ questions
Copy-Item data\evaluation\unanswerable_starter.txt data\evaluation\unanswerable.txt
python scripts/calibrate_scope.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

The result is written to `mlops/baselines/rag_config.json` and loaded by the backend at start-up. Re-run it after changing the embedder, the corpus or the chunking.

<details>
<summary><b>Frontend development without Docker</b></summary>

```bash
cd frontend
npm ci
npm run typecheck && npm run lint && npm test
npm run dev          # http://localhost:5173
```

The dev server proxies `/api` to `localhost:8000`, so the backend must be running.

</details>

## Configuration

| Variable | Meaning |
|---|---|
| `DATASET_REVISION` | Pinned ArabicRAGB commit SHA |
| `LLM_BASE_URL` · `LLM_API_KEY` · `LLM_MODEL` | OpenAI-compatible provider |
| `LLM_PRICE_IN_PER_M` · `LLM_PRICE_OUT_PER_M` | USD per 1M tokens, for cost tracking |
| `EMBEDDING_MODEL` | Default `paraphrase-multilingual-MiniLM-L12-v2` |
| `QDRANT_URL` · `QDRANT_COLLECTION` | Vector store; production uses the alias `arabicragb_live` |
| `RETRIEVAL_MODE` | `hybrid` (default) or `dense`. Measure before trusting hybrid. |
| `TOP_K` | Passages given to the model |
| `GROUNDING_MODE` · `MIN_SUPPORT` | `strict` (default) removes unsupported sentences; `flag` only reports; `off` |
| `MIN_DENSE_SCORE` | Out-of-scope threshold; normally written by calibration, not set by hand |
| `CACHE_MAX_ITEMS` · `CACHE_TTL_S` | Answer cache size and lifetime |
| `ENVIRONMENT` · `CORS_ORIGINS` · `METRICS_TOKEN` | `production` requires explicit origins and a metrics token |
| `ASK_RATE_LIMIT_PER_MIN` · `TRUST_PROXY` | Per-IP limit; `TRUST_PROXY=1` only behind your own proxy |
| `MLFLOW_TRACKING_URI` | For example `http://localhost:5000` |

The LLM key is needed only for answering and for generation evaluation; corpus building, indexing and retrieval evaluation never call the LLM. See [`.env.example`](.env.example) for every option, including the opt-in chunking settings.

## API Reference

No authentication. Full reference: [`docs/api/api.md`](docs/api/api.md).

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "..."}'
```

Response shape (values are illustrative):

```json
{
  "status": "answered",
  "answer": "… [S1]",
  "sources": [{
    "rank": 1, "passage_id": "…", "title": "…", "text": "…",
    "score": 0.71, "cited": true, "source_url": "…", "source_category": "…"
  }],
  "meta": {
    "cached": false, "latency_ms": 1800, "trace_id": "…", "model": "…",
    "prompt_version": "rag-ar-v2", "grounding_score": 1.0,
    "removed_sentences": 0, "pii_masked": []
  }
}
```

`rank` equals the number in `[S#]`. Out-of-scope questions return `"status": "out_of_scope"`, a refusal message and `"sources": []`.

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/ask` | Ask a question |
| `GET /api/v1/examples` | Real in-scope example questions from the dev split |
| `POST /api/v1/feedback` | Thumbs up or down, counted in metrics only |
| `GET /api/v1/health` · `GET /api/v1/ready` | Liveness and readiness |
| `GET /metrics` | Prometheus, bearer `METRICS_TOKEN` |

Errors use `{"error": {"code", "message"}}`: 422 invalid input, 429 rate-limited, 503 LLM unavailable.

## Evaluation

> [!NOTE]
> **No measured results yet.** Fill the table only from files in `mlops/reports/`.

### Methodology

- **Splits:** a deterministic dev subset carved from train is used for every decision. The official test split is used **once**, at the end, with `--final`; the chunking experiment has no such option at all.
- **Metrics:** Recall@K, Hit Rate@K, MRR, nDCG@K, and Precision@K (capped at 1/K on this benchmark). Reports include breakdowns by dialect and complexity, and a `_failures.jsonl` with the gold passage's rank for failure analysis.
- **End to end:** a fixed, stratified golden set measures answer rate, false refusals, correct refusals, hallucinated answers, citation and grounding quality, latency, tokens and cost.
- **Statistics:** chunking comparisons use paired bootstrap resampling **clustered by gold passage** (queries sharing a passage are not independent), with select-on-half-A and confirm-on-half-B.
- **Not measured yet:** faithfulness and answer correctness by an LLM judge or human review. The grounding check is a lexical heuristic.

### Reproduce

```bash
# 1. baseline on the dev split (raw query), then with query normalization
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --mode dense --no-normalize-query
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --mode dense

# 2. other embedders, then BM25 and hybrid (optionally --stem, --reranker <model>)
python scripts/evaluate_retrieval.py --embedder BAAI/bge-m3 --mode dense
python scripts/evaluate_retrieval.py --embedder <model> --mode hybrid

# 3. chunking experiment (dev only); read docs/experiments/chunking.md before adopting a winner
python scripts/evaluate_chunking.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# 4. end to end on a fixed golden set (real LLM calls, costs money)
python scripts/make_golden_set.py --n 200
python scripts/evaluate_rag.py

# 5. final numbers, once only
python scripts/evaluate_retrieval.py --embedder <best> --mode <best> --split test --final
```

### Results

| Experiment | Recall@5 | Recall@10 | MRR | nDCG@10 | Hit Rate |
|---|---|---|---|---|---|
| Dense, raw query | – | – | – | – | – |
| Dense, normalized query | – | – | – | – | – |
| BGE-M3 | – | – | – | – | – |
| Hybrid (BM25 + RRF) | – | – | – | – | – |
| Best chunking configuration | – | – | – | – | – |

A retrieval improvement is **not accepted on Recall or MRR alone**: the candidate index must also keep citation correctness, unsupported-sentence rate, hallucinated-answer rate and refusal accuracy no worse than the baseline (details in [`docs/experiments/chunking.md`](docs/experiments/chunking.md)).

## Verified Behaviours

These behaviours are covered by unit tests on synthetic data (no network, Qdrant or LLM needed). They show the logic works; they say nothing about quality on the real corpus.

| Behaviour | Test |
|---|---|
| Invented citation markers are stripped; an answer with no valid citation is refused | `tests/unit/test_generation.py` |
| A fabricated sentence or number is removed under strict grounding; a fully ungrounded answer is refused | `tests/unit/test_hardening.py` |
| An out-of-scope question is refused **without calling the LLM** | `tests/unit/test_hardening.py` |
| PII is masked before the LLM sees the question; injection is blocked before retrieval | `tests/unit/test_hardening.py` |
| The cache avoids a second LLM call and is invalidated by a policy change | `tests/unit/test_hardening.py` |
| API keys never appear in errors or public configuration | `tests/unit/test_generation.py` |
| Index validation catches corrupted text, a wrong vector, a missing point and a changed corpus | `tests/unit/test_hybrid_encoding_validation.py`, `tests/unit/test_chunk_index.py` |
| Promotion is blocked by a failed validation or quality gate, and rolls back by alias | `tests/unit/test_promote.py` |
| Chunks respect the token budget, cover the passage, and map back to character offsets | `tests/unit/test_chunking.py` |
| The experiment cannot load the test split; the baseline arm matches the unchunked path | `tests/unit/test_chunk_experiment.py` |
| The code contains no upload or fine-tuning feature and no committed secrets | `tests/security/test_scope_guards.py` |

## Testing

```bash
pip install -e ".[public,dev]"
ruff check ai backend tests scripts mlops
python -m pytest -q                          # unit + HTTP-level FastAPI tests (live-Qdrant tests are skipped)

cd frontend
npm ci
npm run typecheck && npm run lint && npm test && npm run build
```

Unit tests use synthetic data and need no network, Qdrant or LLM. Live Qdrant integration tests run only when `QDRANT_URL` is set:

```bash
docker run -d -p 6333:6333 qdrant/qdrant:v1.12.4
QDRANT_URL=http://localhost:6333 python -m pytest tests/integration -q
```

A full-stack smoke test (`tests/integration/e2e_server.py`) runs the real backend with a hashing embedder and a local LLM stub. It verifies plumbing, **not** answer quality.

## MLOps and CI/CD

```mermaid
flowchart LR
    PR([Pull request]) --> CI[CI<br/>lint · tests · secret scan]
    CI --> M[Merge to main]
    M --> T[Tag vX.Y.Z]
    T --> B[Build + scan images]
    B --> S[Staging<br/>/ready check]
    S --> A{Manual approval}
    A --> P([Production])
    P -. rollback workflow .-> S
```

| Tool | Role |
|---|---|
| GitHub Actions | CI on every pull request; tagged releases build images, deploy to staging, wait for approval, then deploy to production. A `rollback` workflow redeploys a previous tag. |
| DVC | `dvc repro` runs corpus, index and evaluation stages (plus golden set and scope calibration). The dataset stays on Hugging Face; Qdrant is not tracked. |
| MLflow | Compares experiments (embedder, dense vs. hybrid, reranker, chunking, prompt). There is no trained model, so no model registry. |
| Index promotion | `scripts/promote_index.py` validates a new collection and its quality, then switches the `arabicragb_live` alias. Rollback is one alias change. |
| Monitoring | Prometheus alerts for errors, latency, refusal spikes, retrieval drift, grounding drop, LLM errors and cost; a Grafana dashboard. |

```bash
dvc repro
docker compose --profile mlops up -d mlflow
docker compose --profile monitoring up -d
git tag v0.1.0 && git push origin v0.1.0
```

In GitHub, create the `staging` and `production` environments and enable **Required reviewers** on production: that is the manual approval step. Details (Arabic): [`docs/mlops/production-pipeline.md`](docs/mlops/production-pipeline.md).

## Security and Reliability

| Mechanism | Details |
|---|---|
| No accounts, no uploads | The only knowledge source is the fixed dataset. |
| Guardrails | PII masked before retrieval, the LLM, the cache key and logs; injection-style requests blocked. |
| Rate limiting | Per client IP, in-process (use Redis for several replicas). |
| Untrusted context | Retrieved passages are escaped inside delimiters. |
| Citation enforcement | Invented source ids never reach the user. |
| Secrets | Environment variables only; never in logs or errors. |
| Production guard | The app refuses to start in production without explicit CORS origins and a metrics token. |
| Safe promotion | A failed validation or quality gate leaves production untouched. |

A self-review (not an external audit) is in [`docs/security/security-review.md`](docs/security/security-review.md).

## Project Structure

<details>
<summary><b>Click to expand the project tree</b></summary>

```text
Dalil/
├── ai/                          # framework-free RAG core (standard library only)
│   ├── dataset/                 # schema, validation, passage preparation, profiling, split policy
│   ├── preprocessing/           # Arabic normalization and corpus cleaning
│   ├── chunking/                # token-based chunkers (full, sentence, recursive)
│   ├── embeddings/              # embedder interface, sentence-transformers wrapper, disk cache
│   ├── retrieval/               # Qdrant and NumPy stores, dense retriever, BM25, hybrid (RRF)
│   ├── reranking/               # optional cross-encoder
│   ├── context/                 # duplicate removal, budget, matched-passage windows
│   ├── prompts/                 # Arabic prompt v2, injection handling
│   ├── generation/              # LLM adapter, citation validator, grounding check
│   ├── guardrails/              # PII masking, injection blocking
│   ├── observability/           # tracer, cost estimate
│   ├── orchestration/           # RAG orchestrator, cache, policy config, engine factory
│   ├── evaluation/              # metrics, golden set, calibration, chunking experiment, quality gate
│   └── pipeline/                # corpus build and data gate, indexing, index promotion
│
├── backend/app/                 # public FastAPI app (accounts mode kept as legacy)
├── frontend/                    # React + Tailwind RTL single-page UI
├── scripts/                     # inspect, build, index, evaluate, calibrate, promote, diagnose
├── mlops/                       # baselines, reports, experiment tracking
├── deployment/                  # production compose override, Prometheus alerts, Grafana
├── data/                        # processed corpus (generated), evaluation sets
├── docs/                        # architecture, experiments, MLOps, security, brand assets
├── tests/  backend/tests/       # unit, security and integration tests
│
├── params.yaml  dvc.yaml  docker-compose.yml  pyproject.toml  .env.example
├── STATUS.md
└── README.md
```

</details>

## Design Decisions

- **Passages only are indexed.** Evaluation questions are never in the index, which reduces leakage.
- **One normalization for queries and passages.** A dialect query with diacritics is not penalized for an indexing-time artefact.
- **The model sees `S1..Sn`, never raw ids.** Citations can be verified mechanically and invented ones removed.
- **The scope gate runs before generation.** It saves cost and removes the chance of an invented answer to an unanswerable question.
- **Thresholds are calibrated, not guessed.** The out-of-scope threshold depends on the embedder, so it is derived from labelled questions and refused if there are too few.
- **Cleaning keeps three text versions.** The original is never altered, so any cleaning rule can be audited or reversed.
- **Nothing is adopted on a hunch.** Hybrid retrieval, the reranker and chunking are switchable and stay off or optional until an experiment shows a gain without hurting faithfulness.
- **The test split stays untouched** until one final run with `--final`.
- **No login.** Abuse protection comes from rate limiting, guardrails, length limits and the cache.

## Known Limitations

- Relevance labels are synthetic, so retrieval metrics only approximate real quality.
- The scope gate is off until calibrated; the grounding check is a lexical heuristic that can over-remove heavily paraphrased sentences.
- Dialects, especially Maghrebi, are expected to be weaker; the dialect labels themselves look noisy.
- The default embedder reads about 128 tokens while passages average about 2,400 characters. Chunking addresses this but is off by default until it wins an experiment.
- Each question is answered on its own: there is no conversation memory or follow-up rewriting.
- One LLM provider, no fallback. The cache and rate limiter are per process.
- No automated backups yet; alert thresholds are starting points.
- Arabic only, and ArabicRAGB is the only knowledge source. The data is a static snapshot (December 2025).

## Roadmap

- [ ] Run the full pipeline locally and fix first-run issues
- [ ] Measure the baseline and set the quality-gate threshold
- [ ] Review the out-of-scope question list and calibrate the gate
- [ ] Run the chunking experiment and adopt a configuration only if it passes every gate
- [ ] Build a small human-reviewed golden set (100–200 questions)
- [ ] Compare embedders, hybrid retrieval and a reranker
- [ ] Claim-level faithfulness evaluation (extract claims, verify each against its evidence, validate any LLM judge on hand-reviewed examples)
- [ ] Dialect query rewriting to MSA
- [ ] Fallback LLM provider and Redis rate limiting
- [ ] Qdrant snapshots and alert tuning from real traffic
- [ ] Add a real screenshot (`docs/assets/screenshot.png`)

## Documentation

| Topic | File |
|---|---|
| What is verified vs. only written | [`STATUS.md`](STATUS.md) |
| C4 architecture mapping | [`docs/architecture/c4-mapping.md`](docs/architecture/c4-mapping.md) |
| Hallucination and out-of-scope design | [`docs/hallucination-and-scope.md`](docs/hallucination-and-scope.md) |
| Chunking experiment and adoption gates | [`docs/experiments/chunking.md`](docs/experiments/chunking.md) |
| Dataset schema and verified facts | [`docs/ai/dataset-schema.md`](docs/ai/dataset-schema.md) |
| API reference | [`docs/api/api.md`](docs/api/api.md) |
| Release pipeline (Arabic) | [`docs/mlops/production-pipeline.md`](docs/mlops/production-pipeline.md) |
| Weaknesses and fixes (Arabic) | [`docs/weaknesses-and-fixes.md`](docs/weaknesses-and-fixes.md) |
| Security self-review | [`docs/security/security-review.md`](docs/security/security-review.md) |

## Attribution and License

Dalil is built on the **ArabicRAGB** dataset by Hesham Haroun, licensed **CC BY-SA 4.0** according to its Hugging Face metadata. Keep the attribution below, and note that ShareAlike applies to adapted data (for example published passage files or indexes). This is not legal advice.

```bibtex
@dataset{arabicragb2025,
  title     = {ArabicRAGB: Arabic Retrieval-Augmented Generation Benchmark},
  author    = {Hesham Haroun},
  year      = {2025},
  publisher = {Hugging Face},
  url       = {https://huggingface.co/datasets/HeshamHaroon/ArabicRAGB}
}
```

**Code license:** none chosen yet. Add a `LICENSE` file before making the repository public.

<p align="center">
  <img src="docs/assets/divider.svg" width="100%" alt="">
</p>

<p align="center">
  <img src="docs/assets/logo.svg" width="64" alt="Dalil logo"><br>
  <b>Dalil · دليل</b> — اسأل بالعربية، واحصل على إجابة موثّقة بالمصادر
</p>

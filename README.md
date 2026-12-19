<div align="center">

<img src="docs/assets/banner.svg" alt="Dalil - Arabic RAG assistant" width="100%"/>

<a href="https://github.com/FadyThabet12/Dalil">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1200&color=58A6FF&center=true&vCenter=true&width=760&lines=Ask+in+Arabic.+Get+grounded+answers.;Hybrid+retrieval+on+the+ArabicRAGB+benchmark;Every+claim+is+cited+and+checked;Says+%22this+is+outside+my+data%22+instead+of+guessing" alt="Typing animation" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Tailwind](https://img.shields.io/badge/Tailwind-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-DC244C?style=for-the-badge&logo=qdrant&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![DVC](https://img.shields.io/badge/DVC-13ADC7?style=for-the-badge&logo=dvc&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?style=for-the-badge&logo=mlflow&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=for-the-badge&logo=prometheus&logoColor=white)

![Language](https://img.shields.io/badge/Language-Arabic%20%F0%9F%87%B8%F0%9F%87%A6-success?style=flat-square)
![Status](https://img.shields.io/badge/status-pre--evaluation-orange?style=flat-square)
![Last commit](https://img.shields.io/github/last-commit/FadyThabet12/Dalil?style=flat-square&color=58A6FF)
![Repo size](https://img.shields.io/github/repo-size/FadyThabet12/Dalil?style=flat-square&color=3FB950)

<h3>دليل — اسأل بالعربية، واحصل على إجابة موثّقة بالمصادر</h3>

</div>

**Dalil** (دليل, "guide") is an Arabic **Retrieval-Augmented Generation (RAG)** assistant. Open one page, ask a question in Modern Standard Arabic or a dialect, and get an answer **grounded in passages** from the fixed **ArabicRAGB** dataset, with the sources shown right next to it.

There is **no login and no upload**. When the data cannot answer a question, Dalil says so instead of guessing.

<img src="docs/assets/divider.svg" width="100%" alt=""/>

<table>
<tr>
<td width="33%" valign="top">

### 💬 Ask
One clean Arabic RTL page with a light/dark theme. Type a question or pick a real example. No account needed.

</td>
<td width="33%" valign="top">

### 📚 Verify
Click `S1`, `S2` … to open the exact passage behind each claim. Invented citations are removed.

</td>
<td width="33%" valign="top">

### 🧭 Stay honest
Out-of-scope or unsupported questions get a clear refusal, not a made-up answer.

</td>
</tr>
</table>

> [!NOTE]
> **Pre-evaluation.** The code and unit tests exist, but **no retrieval or generation quality has been measured on ArabicRAGB yet**, and the Docker, CI and web-app paths have not been run end to end. Every number in this README's results table must come from a real run. Read [`STATUS.md`](STATUS.md) for exactly what is verified.

## Table of Contents

- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Dataset and Preprocessing](#dataset-and-preprocessing)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Calibrate the Out-of-Scope Gate](#calibrate-the-out-of-scope-gate)
- [API Reference](#api-reference)
- [Evaluation](#evaluation)
- [MLOps and CI/CD](#mlops-and-cicd)
- [Security and Reliability](#security-and-reliability)
- [Testing](#testing)
- [Design Decisions](#design-decisions)
- [Known Limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Acknowledgments](#acknowledgments)

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Key Features

| | Feature | What it does |
|---|---|---|
| 🇸🇦 | **Arabic and dialect questions** | Queries are normalized exactly like the indexed passages. Dialect words are never rewritten. |
| 🎨 | **Clean RTL UI** | One light page (blue / turquoise / gold) with dark mode, no sign-in, answer statuses, real example questions, optional browser dictation, three display modes (verified / source analysis / quick summary), responsive down to 320 px. |
| 🔎 | **Hybrid retrieval** | Multilingual embeddings in Qdrant plus BM25, fused with Reciprocal Rank Fusion. `dense` mode is one setting away. |
| 🧭 | **Out-of-scope gate** | Weak semantic match and weak word overlap means "this is outside my data", with **no LLM call**. Calibrated from data. |
| 📎 | **Citation enforcement** | The model sees sources as `S1..Sn`; unknown markers are stripped; an answer with no valid citation is refused. |
| 🧪 | **Grounding check** | Each sentence must be supported by the passages it cites, and every number must occur in them. Unsupported sentences are removed. |
| 🛡️ | **Guardrails** | PII (emails, phones, national IDs, cards) is masked; prompt-injection attempts are blocked; per-IP rate limiting. |
| ⚡ | **Answer cache** | Repeated questions return instantly. The key includes index, prompt and policy versions. |
| 🔭 | **Tracer and cost** | Per-request spans, token usage and cost. Question text is never logged. |
| 🚦 | **Quality gates** | A bad corpus fails the build; a new index goes live only after validation and a quality gate, with one-step rollback. |

### Answer statuses

| Status | Meaning | Sources shown |
|---|---|---|
| ![answered](https://img.shields.io/badge/answered-10b981?style=flat-square) | Answer supported by cited passages | yes |
| ![out_of_scope](https://img.shields.io/badge/out__of__scope-f59e0b?style=flat-square) | The data cannot answer this question | no |
| ![insufficient](https://img.shields.io/badge/insufficient__evidence-f97316?style=flat-square) | An answer was attempted but could not be verified | no |
| ![unsafe](https://img.shields.io/badge/unsafe-f43f5e?style=flat-square) | Prompt-injection style request, not processed | no |

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## How It Works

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

| Component | Responsibility | Code |
|---|---|---|
| Guardrails | Mask PII, block injection, validate length | `ai/guardrails/` |
| Cache | Skip retrieval and generation for repeated questions | `ai/orchestration/cache.py` |
| Normalization | Arabic normalization that keeps the original text and dialect vocabulary | `ai/preprocessing/` |
| Retrieval | Dense search in Qdrant, BM25, RRF fusion, optional cross-encoder rerank | `ai/retrieval/`, `ai/reranking/` |
| Scope gate | Refuse when relevance shows the data cannot support an answer | `ai/orchestration/rag.py` |
| Generation | Strict Arabic prompt (`rag-ar-v2`), swappable OpenAI-compatible LLM | `ai/prompts/`, `ai/generation/llm.py` |
| Citation and grounding | Map `S#` to real passage ids, strip invented ones, remove unsupported sentences | `ai/generation/` |
| Tracer | Latency, tokens and cost per request | `ai/observability/` |

The architecture follows the C4 diagrams of this project; the box-by-box mapping is in [`docs/architecture/c4-mapping.md`](docs/architecture/c4-mapping.md), and the seven hallucination defences are explained in [`docs/hallucination-and-scope.md`](docs/hallucination-and-scope.md).

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Technology Stack

<div align="center">
<img src="https://skillicons.dev/icons?i=python,fastapi,react,tailwind,docker,git,github,githubactions,prometheus,grafana&perline=10" alt="Tech stack icons"/>
</div>

| Layer | Technologies |
|---|---|
| **Backend** | Python, FastAPI, Uvicorn. Stateless: no database, no accounts |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS (Arabic RTL, single page) |
| **Retrieval and AI** | `paraphrase-multilingual-MiniLM-L12-v2` (default embedder), BGE-M3 and e5 (to be compared), BM25 + RRF, optional cross-encoder reranker, any OpenAI-compatible LLM |
| **Data and infra** | Qdrant, Docker, Docker Compose |
| **MLOps** | DVC, MLflow, GitHub Actions, Prometheus, Grafana |
| **Testing** | `unittest` (core and backend services), Vitest (frontend) |

> The earlier accounts mode (login, conversations, PostgreSQL) is preserved in `backend/app/legacy_main.py` and is **not** served by default.

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Project Structure

<details>
<summary><b>Click to expand the project tree</b></summary>

```text
Dalil/
├── ai/                          # framework-free RAG core (standard library only)
│   ├── dataset/                 # schema, validation, passage preparation, dev/test split policy
│   ├── preprocessing/           # Arabic normalization + corpus cleaning (HTML, wiki, refs, control chars)
│   ├── embeddings/              # embedder interface, sentence-transformers wrapper
│   ├── retrieval/               # Qdrant and NumPy stores, dense retriever, BM25, hybrid (RRF)
│   ├── reranking/               # optional cross-encoder
│   ├── context/                 # duplicate removal and context budget
│   ├── prompts/                 # Arabic prompt v2, injection handling
│   ├── generation/              # LLM adapter, citation validator, grounding check
│   ├── guardrails/              # PII masking, injection blocking
│   ├── observability/           # tracer, cost estimate
│   ├── orchestration/           # RAG orchestrator, cache, policy config, engine factory
│   ├── evaluation/              # metrics, golden set, calibration, quality gate
│   └── pipeline/                # corpus build + data gate, indexing, index promotion
│
├── backend/app/                 # public FastAPI app (main, public_app, public_service)
├── frontend/                    # React + Tailwind RTL single-page UI
├── scripts/                     # inspect_dataset, build_corpus, index_corpus, evaluate_retrieval,
│                                # evaluate_rag, calibrate_scope, make_golden_set, promote_index, check_encoding
├── mlops/                       # baselines, reports, experiment tracking
├── deployment/                  # production compose override, Prometheus alerts, Grafana
├── data/                        # processed corpus (generated), evaluation sets
├── docs/                        # architecture, MLOps, security review, weaknesses, assets
├── tests/  backend/tests/       # unit tests on synthetic data
│
├── params.yaml  dvc.yaml  docker-compose.yml  pyproject.toml  .env.example
└── README.md
```

</details>

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Dataset and Preprocessing

**Dataset:** [ArabicRAGB](https://huggingface.co/datasets/HeshamHaroon/ArabicRAGB), an Arabic RAG benchmark with five dialects and 13,163 query-passage records (train 10,530, test 2,633), pinned to commit `9427b6c04c6bb8c85e45cb32071cf6a7978280d2`. Those records reference **3,500 unique passages in train and 1,980 in test**; most passages serve several queries.

| Property | What it means here |
|---|---|
| **Synthetic relevance** | A query's relevant passage is its own `passage_id`. There are no human judgments, and multi-hop queries point to one passage only. |
| **Precision ceiling** | With one relevant passage, Precision@K can never exceed 1/K. Recall and MRR are the primary metrics. |
| **No page numbers** | The data has none, so the UI never shows any. |
| **No dev split** | A deterministic dev subset is carved from train. The test split is used once, at the end (`--final`). |
| **Corpus choice** | Passages from train and test are indexed; evaluation queries come from the chosen split only. |

### Preprocessing

Every passage keeps **three versions**:

| Version | Used for |
|---|---|
| `original_text` | Exactly as in the dataset. Never modified. |
| `clean_text` | HTML, wiki markup, reference markers `[1]`, control characters and mojibake removed; diacritics and dialect words untouched. Shown to users and the LLM. |
| `normalized_text` | `clean_text` without URLs/emails, then Arabic normalization. This is what gets embedded. |

- Passages that are empty or too short are excluded from the index and listed in `excluded.jsonl`; low-Arabic-ratio passages are only flagged.
- Evaluation queries are **never** dropped; queries whose gold passage was excluded are counted in the report.
- A **data gate** fails the build when too many passages are excluded or conflicting.
- Each passage records its preprocessing version, so a changed config is detectable.
- `scripts/check_encoding.py` diagnoses mojibake such as `Ø§Ù…` (display problem vs. stored data).

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Quick Start

**Prerequisites:** Python 3.11+, Node.js 22, Docker Desktop, and an OpenAI-compatible LLM API key.

```bash
git clone https://github.com/FadyThabet12/Dalil.git
cd Dalil
python -m venv .venv
```

<table>
<tr><td><b>🪟 Windows (PowerShell)</b></td><td><b>🐧 Linux / macOS</b></td></tr>
<tr>
<td>

```powershell
.venv\Scripts\Activate.ps1
pip install -e ".[ml,public,dev]"
Copy-Item .env.example .env
```

</td>
<td>

```bash
source .venv/bin/activate
pip install -e ".[ml,public,dev]"
cp .env.example .env
```

</td>
</tr>
</table>

**1. Pin the dataset revision** and check its license:

```bash
python scripts/inspect_dataset.py
```

> [!IMPORTANT]
> Edit `.env`: set `DATASET_REVISION` (the printed SHA), `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`. Put the same SHA in `params.yaml`.

**2. Start Qdrant and build the corpus index (once per dataset revision):**

```bash
docker compose config
docker compose up -d qdrant
docker compose --profile init run --rm indexer
```

This downloads the pinned dataset, cleans and validates it (the data gate can stop the build), embeds the passages into Qdrant and writes `data/processed/index_manifest.json`. The first run is slow because the embedding model is downloaded.

**3. Start the app:**

```bash
docker compose up --build -d backend frontend
curl http://localhost:8000/api/v1/ready
```

`"status": "ready"` means the index is available. If you get `not_ready`, the `checks` field says why.

| Service | URL |
|---|---|
| Web app | `http://localhost:8080` |
| Backend API | `http://localhost:8000` |
| Swagger docs | `http://localhost:8000/docs` (disabled when `ENVIRONMENT=production`) |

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

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Configuration

| Variable | Meaning |
|---|---|
| `DATASET_REVISION` | Pinned ArabicRAGB commit SHA |
| `LLM_BASE_URL` · `LLM_API_KEY` · `LLM_MODEL` | OpenAI-compatible provider |
| `LLM_PRICE_IN_PER_M` · `LLM_PRICE_OUT_PER_M` | USD per 1M tokens, for cost tracking |
| `EMBEDDING_MODEL` | Default `paraphrase-multilingual-MiniLM-L12-v2` |
| `QDRANT_URL` · `QDRANT_COLLECTION` | Vector store (production uses the alias `arabicragb_live`) |
| `RETRIEVAL_MODE` | `hybrid` (default) or `dense`. Measure before trusting hybrid |
| `TOP_K` | Passages given to the model |
| `GROUNDING_MODE` · `MIN_SUPPORT` | `strict` (default) removes unsupported sentences; `flag` only reports; `off` |
| `MIN_DENSE_SCORE` | Out-of-scope threshold; normally set by calibration, not by hand |
| `CACHE_MAX_ITEMS` · `CACHE_TTL_S` | Answer cache size and lifetime |
| `ENVIRONMENT` · `CORS_ORIGINS` · `METRICS_TOKEN` | `production` requires explicit origins and a metrics token |
| `ASK_RATE_LIMIT_PER_MIN` · `TRUST_PROXY` | Per-IP limit; `TRUST_PROXY=1` only behind your own proxy |
| `MLFLOW_TRACKING_URI` | e.g. `http://localhost:5000` |

See [`.env.example`](.env.example) for the full list.

## Calibrate the Out-of-Scope Gate

The relevance threshold depends on the embedding model, so it is **calibrated from data, never guessed**. Until you do this the gate is **off** (`/ready` reports `scope_gate: uncalibrated`) and out-of-scope detection relies on the model's refusal plus the citation and grounding checks.

```powershell
# 1. review the starter list, remove anything the corpus CAN answer, extend to 30+ questions
Copy-Item data\evaluation\unanswerable_starter.txt data\evaluation\unanswerable.txt

# 2. calibrate (keeps 98% of known in-scope dev questions, reports how many out-of-scope ones are rejected)
python scripts/calibrate_scope.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

The result is written to `mlops/baselines/rag_config.json` and loaded by the backend at start-up. Re-run it after changing the embedding model or the corpus.

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## API Reference

No authentication. Full list in [`docs/api/api.md`](docs/api/api.md).

### `POST /api/v1/ask`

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

`rank` equals the number in `[S#]`. For out-of-scope questions: `"status": "out_of_scope"`, a refusal message in `answer`, and `"sources": []`.

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/examples` | Real in-scope example questions from the dev split |
| `POST /api/v1/feedback` | Thumbs up/down, counted in metrics only |
| `GET /api/v1/health` · `GET /api/v1/ready` | Liveness and readiness (index non-empty, scope-gate status) |
| `GET /metrics` | Prometheus, bearer `METRICS_TOKEN` |

Errors use `{"error": {"code", "message"}}`: 422 invalid input, 429 rate-limited, 503 LLM unavailable.

## Evaluation

> [!NOTE]
> **No measured results yet.** Fill the table only from files in `mlops/reports/`.

Change **one thing at a time** and keep every report (runs are never overwritten):

```bash
# 1. baseline on the dev split (old behaviour: raw query)
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --mode dense --no-normalize-query
# 2. same, with query normalization
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --mode dense
# 3. other embedders, then BM25 and hybrid (optionally --stem, --reranker <model>)
python scripts/evaluate_retrieval.py --embedder BAAI/bge-m3 --mode dense
python scripts/evaluate_retrieval.py --embedder <model> --mode hybrid
# 4. end-to-end on a fixed golden set (real LLM calls, costs money)
python scripts/make_golden_set.py --n 200
python scripts/evaluate_rag.py
# 5. final numbers, once only
python scripts/evaluate_retrieval.py --embedder <best> --mode <best> --split test --final
```

| Metric | Meaning |
|---|---|
| **Recall@K · Hit Rate@K** | The gold passage appears in the top K |
| **MRR · nDCG@K** | How high the gold passage is ranked |
| **Precision@K** | Capped at 1/K on this benchmark; report it, do not target it |
| **answer_rate · false_refusal_rate** | Answerable questions answered / wrongly refused |
| **correct_refusal_rate · hallucinated_answer_rate** | Out-of-scope questions refused / wrongly answered |
| **gold_cited_rate · unsupported_sentence_rate** | Citation and grounding quality (heuristic) |
| **latency p50/p95 · tokens · cost · error rate** | System metrics |

Each run writes a `_failures.jsonl` with the gold passage's rank, the starting point for failure analysis by dialect. Faithfulness and answer correctness by an LLM judge or human review are **not measured yet**.

### Results (fill from `mlops/reports/`)

| Experiment | Recall@5 | Recall@10 | MRR | nDCG@10 | Hit Rate |
|---|---|---|---|---|---|
| Dense, raw query | – | – | – | – | – |
| Dense, normalized query | – | – | – | – | – |
| BGE-M3 | – | – | – | – | – |
| Hybrid (BM25 + RRF) | – | – | – | – | – |

<img src="docs/assets/divider.svg" width="100%" alt=""/>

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
| **GitHub Actions** | CI on every PR; tagged releases build images, deploy to staging, wait for approval, then production. A `rollback` workflow redeploys a previous tag. |
| **DVC** | `dvc repro` runs corpus → index → evaluate (+ golden set and scope calibration). Dataset stays on Hugging Face; Qdrant is not tracked. |
| **MLflow** | Compares experiments (embedder, dense vs. hybrid, reranker, prompt). There is no trained model, so no model registry. |
| **Index promotion** | `scripts/promote_index.py` validates a new collection and its quality, then switches the `arabicragb_live` alias. Rollback is one alias change. |
| **Monitoring** | Prometheus alerts for errors, latency, refusal spikes, retrieval drift, grounding drop, LLM errors and cost; Grafana dashboard. |

```bash
dvc repro
dvc exp run -S eval.mode=hybrid
docker compose --profile mlops up -d mlflow
docker compose --profile monitoring up -d
git tag v0.1.0 && git push origin v0.1.0
```

> [!TIP]
> In GitHub, create the `staging` and `production` environments and enable **Required reviewers** on production. That is the manual approval step. Details (Arabic): [`docs/mlops/production-pipeline.md`](docs/mlops/production-pipeline.md).

## Security and Reliability

| Mechanism | Details |
|---|---|
| **No accounts, no uploads** | The only knowledge source is the fixed dataset; the app only answers questions. |
| **Guardrails** | PII masked before retrieval, the LLM, the cache key and logs; injection-style requests blocked; length limits. |
| **Rate limiting** | Per client IP, in-process (use Redis for several replicas). |
| **Untrusted context** | Retrieved passages are escaped inside delimiters and treated as untrusted. |
| **Citation enforcement** | Invented source ids never reach the user. |
| **Secrets** | Environment variables only; never in logs, errors or the admin output. |
| **Production guard** | The app refuses to start in production without explicit CORS origins and a metrics token. |
| **Safe promotion** | A failed validation or quality gate leaves production untouched. |

A self-review (not an external audit) is in [`docs/security/security-review.md`](docs/security/security-review.md).

## Testing

```bash
pip install -e ".[public,dev]"               # + qdrant-client for the live tests below
ruff check ai backend tests scripts mlops    # lint (config in pyproject.toml)
python -m pytest -q                          # unit + HTTP-level FastAPI tests (live-Qdrant tests are skipped)

cd frontend
npm ci                                       # uses package-lock.json
npm run typecheck && npm run lint && npm test && npm run build
```

Unit tests use synthetic data and need no network, Qdrant or LLM.

**Live Qdrant integration tests** (index, deep validation, retrieval, chunk indexing, alias promote/rollback) run against a real server and are skipped unless `QDRANT_URL` is set:

```bash
docker run -d -p 6333:6333 qdrant/qdrant:v1.12.4
QDRANT_URL=http://localhost:6333 python -m pytest tests/integration -q
```

**Full-stack smoke test without Docker.** `tests/integration/e2e_server.py` starts the *real* backend (`app_factory` → `from_env` → Qdrant → hybrid retrieval → HTTP LLM client) with only the embedder (hashing) and the LLM (local stub) substituted, so it needs no Hugging Face or LLM access. Index a synthetic corpus with `--embedder hashing` first (`tests/integration/synthetic_corpus.py`, then `scripts/build_corpus.py --from-jsonl` and `scripts/index_corpus.py --embedder hashing`). This verifies plumbing, **not** answer quality.

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## Design Decisions

- Only **passages** are indexed; evaluation questions are kept out of the index.
- The query is normalized exactly like the indexed passages, so dialect queries with diacritics are not penalized.
- The model sees `S1..Sn`, never raw ids, so citations can be verified and invented ones removed.
- The out-of-scope gate runs **before** generation: it saves cost and prevents invented answers.
- Hybrid retrieval and the reranker are switchable; keep them only if an experiment shows a gain.
- The test split stays untouched until one final run with `--final`.
- No login: abuse protection comes from rate limiting, guardrails, length limits and the cache.

## Known Limitations

- Relevance labels are synthetic, so retrieval metrics only approximate real quality.
- The scope gate is off until calibrated; the grounding check is a lexical heuristic that can over-remove heavily paraphrased sentences.
- Dialects, especially Maghrebi, are expected to be weaker; check the failure files per dialect.
- The default embedder truncates long passages (about 128 tokens); chunking is not implemented yet.
- Each question is answered on its own: there is no conversation memory or follow-up rewriting.
- One LLM provider, no fallback. The cache and rate limiter are per process.
- No automated backups yet; alert thresholds are starting points.
- Arabic only, and ArabicRAGB is the only knowledge source.

## Roadmap

- [ ] Run the full pipeline locally and fix first-run issues
- [ ] Inspect real passages (`scripts/peek_dataset.py`) and tune the cleaning rules to the noise found
- [ ] Measure the baseline and set the quality-gate threshold
- [ ] Review the out-of-scope question list and calibrate the gate
- [ ] Build a small human-reviewed golden set (100-200 questions)
- [ ] Compare embedders, hybrid retrieval and a reranker
- [ ] Dialect query rewriting to MSA
- [ ] Passage chunking for long passages
- [ ] Fallback LLM provider and Redis rate limiting
- [ ] Qdrant snapshots and alert tuning from real traffic
- [ ] Add a real screenshot to this README (`docs/assets/screenshot.png`)

## Acknowledgments

Dataset: **ArabicRAGB** by Hesham Haroun (Hugging Face), licensed **CC BY-SA 4.0** according to its Hugging Face metadata. Keep the attribution below, and note that ShareAlike applies to adapted data (for example published passage files or indexes). This is not legal advice.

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

<div align="center">

<img src="docs/assets/divider.svg" width="100%" alt=""/>

<img src="docs/assets/logo.svg" width="72" alt="Dalil logo"/>

**Dalil · دليل**

Built with Python, FastAPI, React, Qdrant and Arabic RAG.

[![GitHub](https://img.shields.io/badge/GitHub-FadyThabet12-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/FadyThabet12)

</div>

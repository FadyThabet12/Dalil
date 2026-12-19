<div align="center">

<img src="docs/assets/logo.svg" width="120" height="120" alt="Dalil Logo"/>

# 🧭 Dalil · دليل: Arabic Grounded RAG Assistant

<a href="https://github.com/FadyThabet12/Dalil">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=24&pause=1200&color=00D9FF&center=true&vCenter=true&width=760&lines=Welcome+to+Dalil;Ask+in+Arabic.+Get+grounded+answers.;Hybrid+retrieval+on+the+ArabicRAGB+benchmark;Says+%22this+is+outside+my+data%22+instead+of+guessing" alt="Typing animation" />
</a>

<p>
  <a href="https://github.com/FadyThabet12/Dalil"><img src="https://img.shields.io/badge/🔥Project-Page-00d9ff?style=for-the-badge&logo=github&logoColor=white&labelColor=1a1a2e"></a>
  <a href="https://huggingface.co/datasets/HeshamHaroon/ArabicRAGB"><img src="https://img.shields.io/badge/📚Dataset-ArabicRAGB-ff6b6b?style=for-the-badge&logo=huggingface&logoColor=white&labelColor=1a1a2e"></a>
  <a href="https://qdrant.tech"><img src="https://img.shields.io/badge/⚡Vector%20DB-Qdrant-4ecdc4?style=for-the-badge&logo=qdrant&logoColor=white&labelColor=1a1a2e"></a>
</p>

<p>
  <img src="https://img.shields.io/github/stars/FadyThabet12/Dalil?color=00d9ff&style=for-the-badge&logo=star&logoColor=white&labelColor=1a1a2e"/>
  <img src="https://img.shields.io/badge/🐍Python-3.11+-4ecdc4?style=for-the-badge&logo=python&logoColor=white&labelColor=1a1a2e">
  <img src="https://img.shields.io/badge/Language-Arabic%20🇸🇦-ff6b6b?style=for-the-badge&labelColor=1a1a2e">
  <img src="https://img.shields.io/badge/status-pre--evaluation-f59e0b?style=for-the-badge&labelColor=1a1a2e">
</p>

<p>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img src="https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB">
  <img src="https://img.shields.io/badge/Tailwind-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white">
  <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white">
  <img src="https://img.shields.io/badge/DVC-13ADC7?style=flat-square&logo=dvc&logoColor=white">
  <img src="https://img.shields.io/badge/MLflow-0194E2?style=flat-square&logo=mlflow&logoColor=white">
  <img src="https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white">
  <img src="https://img.shields.io/badge/Prometheus-E6522C?style=flat-square&logo=prometheus&logoColor=white">
</p>

<h3>دليل — اسأل بالعربية، واحصل على إجابة موثّقة بالمصادر</h3>

<a href="#-quick-start">
  <img src="https://img.shields.io/badge/Quick%20Start-Get%20Started%20Now-00d9ff?style=for-the-badge&logo=rocket&logoColor=white&labelColor=1a1a2e">
</a>

</div>

<img src="docs/assets/divider.svg" width="100%" alt=""/>

## 🎉 News

- [X] [Now] 🧭 **Dalil is in pre-evaluation.** The code and unit tests exist, but retrieval and answer quality have **not** been measured on ArabicRAGB yet. See [`STATUS.md`](STATUS.md) for what is verified.
- [X] 🚦 **Quality gates** are in place: a bad corpus fails the build, and a new index goes live only after validation, with one-step rollback.
- [X] 🛡️ **Guardrails, answer cache and tracer** are wired into the request pipeline.
- [X] 🧪 **Grounding check** removes sentences that the cited passages do not support.
- [X] 🎨 **No-login Arabic RTL web page** with light/dark theme and real example questions.
- [ ] 📈 Measured baseline and embedder comparison (next).

---

## 🌟 System Overview

*Grounded Arabic Question Answering*

Arabic RAG systems often **answer confidently from nothing**: the retriever finds loosely related text, the model fills the gaps, and the user cannot tell what is true. Dialects, mixed diacritics and noisy web text make this worse.

**Dalil** (دليل, "guide") is an Arabic **Retrieval-Augmented Generation (RAG)** assistant built to avoid that. You open one page, ask a question in Modern Standard Arabic or a dialect, and get an answer **grounded in passages** from the fixed **ArabicRAGB** dataset, with the sources shown next to it.

There is **no login and no upload**. When the data cannot answer a question, Dalil says so and does **not** call the LLM.

<table>
<tr>
<td width="33%" valign="top">

### 💬 Ask
One clean Arabic RTL page. Type a question or pick a real example. No account.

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

### 🎯 Key Features

- **🇸🇦 Arabic and Dialect Questions** - Queries are normalized exactly like the indexed passages; dialect words are never rewritten
- **🔎 Hybrid Retrieval** - Multilingual embeddings in Qdrant plus BM25, fused with Reciprocal Rank Fusion (`dense` mode is one setting away)
- **🧭 Out-of-Scope Gate** - Weak semantic match and weak word overlap means "outside my data", with no LLM call; calibrated from data
- **📎 Citation Enforcement** - The model sees sources as `S1..Sn`; unknown markers are stripped; an answer with no valid citation is refused
- **🧪 Grounding Check** - Each sentence must be supported by the passages it cites, and every number must occur in them
- **🛡️ Guardrails** - PII masking, prompt-injection blocking, per-IP rate limiting
- **⚡ Answer Cache and 🔭 Tracer** - Instant repeated answers; per-request latency, tokens and cost (question text is never logged)
- **🚦 Quality Gates** - Corpus data gate, index validation, evaluation quality gate and alias-based rollback

---

## 🏗️ Algorithm & Architecture

### Core Algorithm

**Dalil** implements a **multi-stage grounded pipeline**: every request is checked on the way in, retrieved against a validated index, gated for relevance, answered under strict citation rules, and verified before it reaches the user.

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

### 1. Corpus Preparation Stage

Passages are cleaned and validated **before** they are embedded. Every passage keeps three versions:

| Version | Used for |
|---|---|
| `original_text` | Exactly as in the dataset. Never modified. |
| `clean_text` | HTML, wiki markup, reference markers `[1]`, control characters and mojibake removed; diacritics and dialect words untouched. Shown to users and the LLM. |
| `normalized_text` | `clean_text` without URLs/emails, then Arabic normalization. This is what gets embedded. |

**Key Components:**

- **🧹 Cleaning rules** - Remove noise without changing meaning or dialect vocabulary (`ai/preprocessing/`)
- **🚧 Data gate** - Fails the build when too many passages are excluded or conflicting; excluded passages are listed in `excluded.jsonl`
- **🔖 Versioning** - Each passage records its preprocessing version, so a changed config is detectable
- **🔬 Encoding diagnostic** - `scripts/check_encoding.py` separates display problems from stored mojibake such as `Ø§Ù…`

### 2. Query Processing and Guardrails Stage

- **🛡️ PII masking** - Emails, phones, national IDs and cards are masked before retrieval, the LLM, the cache key and logs
- **🚫 Injection blocking** - Prompt-injection style requests get the `unsafe` status and are not processed
- **⏱️ Rate limiting** - Per client IP, with length limits on the question
- **⚡ Cache lookup** - The key includes index, prompt and policy versions, so stale answers are never served after a change
- **🧹 Query normalization** - The same normalization used for the indexed passages, so dialect queries with diacritics are not penalized

### 3. Retrieval and Scope Gate Stage

- **🔎 Dense search** - Multilingual embeddings searched in Qdrant (cosine distance)
- **🔤 BM25** - Keyword scoring, optionally with stemming
- **🔀 RRF fusion** - Reciprocal Rank Fusion merges the dense and BM25 rankings
- **🎯 Optional reranker** - A cross-encoder, kept only if an experiment shows a gain
- **🧭 Scope gate** - If the best passage is not relevant enough, Dalil answers "outside my data" and stops. The threshold is **calibrated from data**, never guessed

### 4. Grounded Generation Stage

- **🤖 Strict Arabic prompt** (`rag-ar-v2`) with passages escaped inside delimiters and treated as untrusted
- **🏷️ Aliases `S1..Sn`** - The model never sees raw passage ids
- **📎 Citation enforcer** - Maps `S#` back to real passage ids, strips invented ones, and refuses an answer with no valid citation
- **🧪 Grounding check** - Removes sentences not supported by their cited passages, and numbers that do not occur in them
- **🔌 Swappable LLM** - Any OpenAI-compatible provider

### 5. Observability and Release Stage

- **🔭 Tracer** - Per-request spans, tokens and cost
- **📊 Metrics** - Prometheus endpoint and Grafana dashboard
- **🚦 Index promotion** - A new Qdrant collection goes live only after deep validation and a quality gate; rollback is one alias change

### Answer statuses

| Status | Meaning | Sources shown |
|---|---|---|
| ![answered](https://img.shields.io/badge/answered-10b981?style=flat-square) | Answer supported by cited passages | yes |
| ![out_of_scope](https://img.shields.io/badge/out__of__scope-f59e0b?style=flat-square) | The data cannot answer this question | no |
| ![insufficient](https://img.shields.io/badge/insufficient__evidence-f97316?style=flat-square) | An answer was attempted but could not be verified | no |
| ![unsafe](https://img.shields.io/badge/unsafe-f43f5e?style=flat-square) | Prompt-injection style request, not processed | no |

---

## 🚀 Quick Start

*Initialize Your Arabic RAG*

### Installation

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

#### Optional Dependencies

- **`[ml]`** - Embedding model, BM25 and evaluation tools (sentence-transformers and friends)
- **`[public]`** - FastAPI app and Qdrant client
- **`[dev]`** - Tests and lint (`pytest`, `ruff`)

### Usage Examples

#### 1. Pin the dataset revision

```bash
python scripts/inspect_dataset.py
```

> [!IMPORTANT]
> Edit `.env`: set `DATASET_REVISION` (the printed SHA), `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`. Put the same SHA in `params.yaml`.

#### 2. Build the corpus index (once per dataset revision)

```bash
docker compose config
docker compose up -d qdrant
docker compose --profile init run --rm indexer
```

This downloads the pinned dataset, cleans and validates it (the data gate can stop the build), embeds the passages into Qdrant and writes `data/processed/index_manifest.json`. The first run is slow because the embedding model is downloaded.

#### 3. Run the app

```bash
docker compose up --build -d backend frontend
curl http://localhost:8000/api/v1/ready
```

| Service | URL |
|---|---|
| 🌐 Web app | `http://localhost:8080` |
| 🔌 Backend API | `http://localhost:8000` |
| 📖 Swagger docs | `http://localhost:8000/docs` (disabled when `ENVIRONMENT=production`) |

`"status": "ready"` means the index is available. If you get `not_ready`, the `checks` field says why.

#### 4. Ask a question through the API

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "..."}'
```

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

`rank` equals the number in `[S#]`. For out-of-scope questions you get `"status": "out_of_scope"`, a refusal message, and `"sources": []`. (Values above are illustrative.)

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/ask` | Ask a question |
| `GET /api/v1/examples` | Real in-scope example questions from the dev split |
| `POST /api/v1/feedback` | Thumbs up/down, counted in metrics only |
| `GET /api/v1/health` · `GET /api/v1/ready` | Liveness and readiness |
| `GET /metrics` | Prometheus, bearer `METRICS_TOKEN` |

Errors use `{"error": {"code", "message"}}`: 422 invalid input, 429 rate-limited, 503 LLM unavailable. Full reference: [`docs/api/api.md`](docs/api/api.md).

#### 5. Calibrate the out-of-scope gate

The relevance threshold depends on the embedding model, so it is **calibrated, never guessed**. Until you do this, the gate is **off** (`/ready` reports `scope_gate: uncalibrated`).

```powershell
# review the starter list, remove anything the corpus CAN answer, extend to 30+ questions
Copy-Item data\evaluation\unanswerable_starter.txt data\evaluation\unanswerable.txt

# calibrate (keeps 98% of known in-scope dev questions, reports how many out-of-scope ones are rejected)
python scripts/calibrate_scope.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```

The result is written to `mlops/baselines/rag_config.json` and loaded by the backend at start-up. Re-run it after changing the embedding model or the corpus.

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

---

## 🛠️ Examples

*Practical Scripts*

The `scripts/` directory contains the runnable workflows:

- **`inspect_dataset.py`**: Inspect ArabicRAGB and print the commit SHA and license
- **`build_corpus.py`**: Clean, validate and prepare the corpus (with the data gate)
- **`index_corpus.py`**: Embed passages and write them to Qdrant
- **`evaluate_retrieval.py`**: Retrieval metrics (Recall, MRR, nDCG, Hit Rate) by dialect and complexity
- **`make_golden_set.py`** and **`evaluate_rag.py`**: Fixed golden set and end-to-end RAG evaluation
- **`calibrate_scope.py`**: Calibrate the out-of-scope threshold
- **`promote_index.py`**: Validate a new index and switch the live alias (with rollback)
- **`check_encoding.py`**: Diagnose mojibake in files and Qdrant payloads

**Run the retrieval experiments** (change one thing at a time; reports are never overwritten):

```bash
# 1. baseline on the dev split (raw query)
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

---

## 🔧 Configuration

*System Optimization Parameters*

### Environment Variables

Create a `.env` file (refer to `.env.example`):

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

> **Note**: The LLM key is only needed for answering and for generation evaluation. Corpus building, indexing and retrieval evaluation do not call the LLM.

### Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python, FastAPI, Uvicorn. Stateless: no database, no accounts |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS (Arabic RTL, single page) |
| **Retrieval and AI** | `paraphrase-multilingual-MiniLM-L12-v2` (default), BGE-M3 and e5 (to be compared), BM25 + RRF, optional cross-encoder reranker, any OpenAI-compatible LLM |
| **Data and infra** | Qdrant, Docker, Docker Compose |
| **MLOps** | DVC, MLflow, GitHub Actions, Prometheus, Grafana |
| **Testing** | `unittest`/`pytest` (core and backend), Vitest (frontend) |

> The earlier accounts mode (login, conversations, PostgreSQL) is preserved in `backend/app/legacy_main.py` and is **not** served by default.

### Project Structure

<details>
<summary><b>Click to expand the project tree</b></summary>

```text
Dalil/
├── ai/                          # framework-free RAG core (standard library only)
│   ├── dataset/                 # schema, validation, passage preparation, dev/test split policy
│   ├── preprocessing/           # Arabic normalization + corpus cleaning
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
├── backend/app/                 # public FastAPI app
├── frontend/                    # React + Tailwind RTL single-page UI
├── scripts/                     # workflows listed in "Examples"
├── mlops/                       # baselines, reports, experiment tracking
├── deployment/                  # production compose override, Prometheus alerts, Grafana
├── data/                        # processed corpus (generated), evaluation sets
├── docs/                        # architecture, MLOps, security review, assets
├── tests/  backend/tests/       # unit tests on synthetic data
│
├── params.yaml  dvc.yaml  docker-compose.yml  pyproject.toml  .env.example
└── README.md
```

</details>

---

## 🧪 Supported Data

### Dataset: ArabicRAGB

[ArabicRAGB](https://huggingface.co/datasets/HeshamHaroon/ArabicRAGB) is an Arabic RAG benchmark with five dialects and 13,163 query-passage records (train 10,530, test 2,633), pinned to commit `9427b6c04c6bb8c85e45cb32071cf6a7978280d2`. Those records reference **3,500 unique passages in train and 1,980 in test**; most passages serve several queries.

| Property | What it means here |
|---|---|
| **Synthetic relevance** | A query's relevant passage is its own `passage_id`. No human judgments; multi-hop queries point to one passage only. |
| **Precision ceiling** | With one relevant passage, Precision@K can never exceed 1/K. Recall and MRR are the primary metrics. |
| **No page numbers** | The data has none, so the UI never shows any. |
| **No dev split** | A deterministic dev subset is carved from train. The test split is used once, at the end (`--final`). |
| **Corpus choice** | Passages from train and test are indexed; evaluation queries come from the chosen split only. |

### Question Types

- **Modern Standard Arabic** - Formal questions
- **Dialects** - Five dialects; Maghrebi is expected to be the hardest
- **Out-of-scope** - Questions the corpus cannot answer, which should be refused

---

## 📊 Evaluation

> [!NOTE]
> **No measured results yet.** Fill the table only from files in `mlops/reports/`.

| Metric | Meaning |
|---|---|
| **Recall@K · Hit Rate@K** | The gold passage appears in the top K |
| **MRR · nDCG@K** | How high the gold passage is ranked |
| **Precision@K** | Capped at 1/K on this benchmark; report it, do not target it |
| **answer_rate · false_refusal_rate** | Answerable questions answered / wrongly refused |
| **correct_refusal_rate · hallucinated_answer_rate** | Out-of-scope questions refused / wrongly answered |
| **gold_cited_rate · unsupported_sentence_rate** | Citation and grounding quality (heuristic) |
| **latency p50/p95 · tokens · cost · error rate** | System metrics |

| Experiment | Recall@5 | Recall@10 | MRR | nDCG@10 | Hit Rate |
|---|---|---|---|---|---|
| Dense, raw query | – | – | – | – | – |
| Dense, normalized query | – | – | – | – | – |
| BGE-M3 | – | – | – | – | – |
| Hybrid (BM25 + RRF) | – | – | – | – | – |

Each run writes a `_failures.jsonl` with the gold passage's rank, the starting point for failure analysis by dialect. Faithfulness and answer correctness by an LLM judge or human review are **not measured yet**.

---

## 🔁 MLOps and CI/CD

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
| **DVC** | `dvc repro` runs corpus → index → evaluate (+ golden set and scope calibration). The dataset stays on Hugging Face; Qdrant is not tracked. |
| **MLflow** | Compares experiments (embedder, dense vs. hybrid, reranker, prompt). There is no trained model, so no model registry. |
| **Index promotion** | `scripts/promote_index.py` validates a new collection and its quality, then switches the `arabicragb_live` alias. |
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

---

## 🔒 Security and Reliability

| Mechanism | Details |
|---|---|
| **No accounts, no uploads** | The only knowledge source is the fixed dataset. |
| **Guardrails** | PII masked before retrieval, the LLM, the cache key and logs; injection-style requests blocked. |
| **Rate limiting** | Per client IP, in-process (use Redis for several replicas). |
| **Untrusted context** | Retrieved passages are escaped inside delimiters. |
| **Citation enforcement** | Invented source ids never reach the user. |
| **Secrets** | Environment variables only; never in logs or errors. |
| **Production guard** | The app refuses to start in production without explicit CORS origins and a metrics token. |
| **Safe promotion** | A failed validation or quality gate leaves production untouched. |

A self-review (not an external audit) is in [`docs/security/security-review.md`](docs/security/security-review.md).

---

## ✅ Testing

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

---

## ⚠️ Known Limitations

- Relevance labels are synthetic, so retrieval metrics only approximate real quality.
- The scope gate is off until calibrated; the grounding check is a lexical heuristic that can over-remove heavily paraphrased sentences.
- Dialects, especially Maghrebi, are expected to be weaker; check the failure files per dialect.
- The default embedder truncates long passages (about 128 tokens); chunking is not implemented yet.
- Each question is answered on its own: there is no conversation memory or follow-up rewriting.
- One LLM provider, no fallback. The cache and rate limiter are per process.
- No automated backups yet; alert thresholds are starting points.
- Arabic only, and ArabicRAGB is the only knowledge source.

## 🗺️ Roadmap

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
- [ ] Add a real screenshot (`docs/assets/screenshot.png`)

---

## 📖 Citation

*Dataset Reference*

Dalil is built on the **ArabicRAGB** dataset by Hesham Haroun, licensed **CC BY-SA 4.0** according to its Hugging Face metadata. If you use the data, please keep the attribution below, and note that ShareAlike applies to adapted data (for example published passage files or indexes). This is not legal advice.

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

---

## 🔗 Related Projects

*Ecosystem and Building Blocks*

| Project | Description |
|---|---|
| [Qdrant](https://github.com/qdrant/qdrant) | Vector database used for dense search |
| [Sentence-Transformers](https://github.com/UKPLab/sentence-transformers) | Multilingual embedding models |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3) | Candidate stronger multilingual embedder |
| [FastAPI](https://github.com/fastapi/fastapi) | Backend framework |
| [DVC](https://github.com/iterative/dvc) · [MLflow](https://github.com/mlflow/mlflow) | Pipeline and experiment tracking |
| [RAG-Anything](https://github.com/HKUDS/RAG-Anything) | The multimodal RAG framework whose README layout inspired this one |

---

## 🤝 Contribution

*Join the Effort*

Issues and pull requests are welcome. Please open an issue first to discuss larger changes, and keep any new metric honest: it must come from a real run, with the report saved under `mlops/reports/`.

<div align="center">

<img src="docs/assets/divider.svg" width="100%" alt=""/>

<a href="https://github.com/FadyThabet12/Dalil">
  <img src="https://img.shields.io/badge/⭐%20Star%20us%20on%20GitHub-1a1a2e?style=for-the-badge&logo=github&logoColor=white">
</a>
<a href="https://github.com/FadyThabet12/Dalil/issues">
  <img src="https://img.shields.io/badge/🐛%20Report%20Issues-ff6b6b?style=for-the-badge&logo=github&logoColor=white">
</a>
<a href="https://github.com/FadyThabet12/Dalil/discussions">
  <img src="https://img.shields.io/badge/💬%20Discussions-4ecdc4?style=for-the-badge&logo=github&logoColor=white">
</a>

<br/><br/>

**Dalil · دليل** — اسأل بالعربية، واحصل على إجابة موثّقة

Built with Python, FastAPI, React, Qdrant and Arabic RAG.

[![GitHub](https://img.shields.io/badge/GitHub-FadyThabet12-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/FadyThabet12)

</div>

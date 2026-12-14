<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=220&section=header&text=Arabic%20Document%20Intelligence&fontSize=42&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Ask%20in%20Arabic.%20Get%20grounded%20answers%20with%20sources.&descSize=18&descAlignY=60" alt="ADIP banner" width="100%"/>

<a href="https://github.com/<your-username>/arabic-document-intelligence">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1200&color=58A6FF&center=true&vCenter=true&width=760&lines=Arabic-first+RAG+on+the+ArabicRAGB+benchmark;Dialect-aware+retrieval+with+Qdrant;Citation+enforcement+%2B+grounding+checks;Says+%22this+is+outside+my+data%22+instead+of+guessing" alt="Typing animation" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Qdrant](https://img.shields.io/badge/Qdrant-DC244C?style=for-the-badge&logo=qdrant&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![DVC](https://img.shields.io/badge/DVC-13ADC7?style=for-the-badge&logo=dvc&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?style=for-the-badge&logo=mlflow&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)

![Last Commit](https://img.shields.io/github/last-commit/<your-username>/arabic-document-intelligence?style=flat-square&color=58A6FF)
![Repo Size](https://img.shields.io/github/repo-size/<your-username>/arabic-document-intelligence?style=flat-square&color=3FB950)
![Language](https://img.shields.io/badge/Language-Arabic%20%F0%9F%87%B8%F0%9F%87%A6-success?style=flat-square)

</div>

---

**Arabic Document Intelligence Platform (ADIP)** is an Arabic-first **Retrieval-Augmented Generation (RAG)** system. Open the page, ask a question in Arabic (Modern Standard or dialect), and get an answer **grounded in retrieved passages** from the fixed **ArabicRAGB** dataset, with the sources shown next to it.

There is **no login and no upload**. If the question is outside the data, the assistant says so instead of guessing, and **no LLM call is made** in that case.

> 🎓 Graduation project, Level 2 Summer Training (RAG track).

## 📑 Table of Contents

- [✨ Key Features](#-key-features)
- [🏗️ System Architecture](#️-system-architecture)
- [🧰 Technology Stack](#-technology-stack)
- [📁 Project Structure](#-project-structure)
- [🗂️ Dataset & Preprocessing](#️-dataset--preprocessing)
- [🚀 Installation & Setup](#-installation--setup)
- [⚙️ Environment Variables](#️-environment-variables)
- [🔌 API Reference](#-api-reference)
- [📊 Evaluation](#-evaluation)
- [🔁 MLOps & CI/CD](#-mlops--cicd)
- [🔒 Security & Reliability](#-security--reliability)
- [🧪 Testing](#-testing)
- [🧠 Design Decisions](#-design-decisions)
- [⚠️ Known Limitations](#️-known-limitations)
- [🔮 Future Improvements](#-future-improvements)
- [👥 Team](#-team)

---

## ✨ Key Features

| | Feature | Description |
|---|---|---|
| 🇸🇦 | **Arabic & Dialect Questions** | Ask in MSA or dialect; queries are normalized the same way as the indexed passages. |
| 🌈 | **Simple Colorful UI** | One Arabic RTL page: type a question, read the answer and sources. No sign-in. |
| 🔎 | **Dense Retrieval** | Multilingual embeddings searched in Qdrant (cosine distance). |
| 🔀 | **Hybrid Option** | BM25 + Reciprocal Rank Fusion, enabled only when experiments show it helps. |
| 🛑 | **Out-of-Scope Gate** | If the best passage is too far away, the answer is "this is outside my data", with no LLM call. |
| 📚 | **Source Panel** | Click `S1`, `S2`… to see the exact passage behind each citation. |
| ✅ | **Citation Enforcement** | Sources are given to the model as aliases `S1..Sn`; unknown markers are stripped. |
| 🧱 | **Grounding Check** | An answer with no valid citation is replaced by the insufficient-evidence message. |
| 🛡️ | **Guardrails** | Length, PII and prompt-injection checks plus rate limiting. |
| ⚡ | **Answer Cache** | Repeated questions return instantly without calling the LLM. |
| 🔭 | **Tracer** | Latency, token usage and retrieved passage IDs logged per request. |
| 🧪 | **Quality Gate** | A new index goes live only if it passes validation and beats the baseline. |

---



## 🏗️ System Architecture

```mermaid
flowchart TD
    A([🧑 Arabic Question]) --> B[🛡️ Guardrails<br/>length · PII · injection · rate limit]
    B --> C{⚡ Cache hit?}
    C -- yes --> Z([💬 Cached Answer])
    C -- no --> D[🧹 Normalize Query<br/>same as indexed passages]
    D --> E[🧠 Embed + Retrieve<br/>Qdrant top-K]
    E --> F{🛑 Best passage<br/>close enough?}
    F -- no --> G([🚫 Outside my data<br/>no LLM call])
    F -- yes --> H[🤖 LLM Generation<br/>sources as S1..Sn]
    H --> I[✅ Citation Enforcer<br/>+ Grounding Check]
    I --> J[🔭 Tracer + Cache Store]
    J --> K([💬 Answer + Sources])

    style A fill:#1f6feb,stroke:#58a6ff,color:#fff
    style G fill:#bf8700,stroke:#f2cc60,color:#fff
    style K fill:#238636,stroke:#3fb950,color:#fff
    style F fill:#8957e5,stroke:#bc8cff,color:#fff
```

### Pipeline Components

| Component | Responsibility |
|---|---|
| 🛡️ Guardrails | Reject oversized, PII-containing or injection-like input; rate limit. |
| ⚡ Cache | Skip retrieval and generation for repeated questions. |
| 🧹 Normalization | Arabic text normalization that keeps the original text and never rewrites dialect words. |
| 🧠 Retrieval | Embeds the query and fetches the top-K passages from Qdrant. |
| 🛑 Scope gate | Refuses when retrieval distance shows the data cannot support an answer. |
| 🤖 Generation | Answers only from the given sources and cites `[S1]`. |
| ✅ Citation enforcer | Maps `S1..Sn` back to real passage IDs and removes invented citations. |
| 🔭 Tracer | Logs latency, tokens and retrieved IDs for monitoring. |

---

## 🧰 Technology Stack

<div align="center">

<img src="https://skillicons.dev/icons?i=python,fastapi,react,postgres,docker,git,github,githubactions,prometheus,grafana&perline=10" alt="Tech stack icons"/>

</div>

| Layer | Technologies |
|---|---|
| **Backend** | Python, FastAPI, Uvicorn |
| **Frontend** | React (Arabic RTL), single question page |
| **Retrieval & AI** | `paraphrase-multilingual-MiniLM-L12-v2` (default), BGE-M3 and e5 (evaluated), BM25 + RRF (optional), cross-encoder reranker (optional, off by default), any OpenAI-compatible LLM |
| **Data & Infra** | Qdrant, PostgreSQL, Docker, Docker Compose |
| **MLOps** | DVC, MLflow, GitHub Actions, Prometheus, Grafana |
| **Testing** | `unittest`, frontend tests, retrieval and generation evaluation scripts |

---

## 📁 Project Structure

<details>
<summary><b>Click to expand the project tree</b></summary>

```text
arabic-document-intelligence/
│
├── ai/                          # dependency-free RAG core
│   ├── preprocessing/           # Arabic normalization, corpus cleaning
│   ├── indexing/                # embeddings, Qdrant adapter, index validation
│   ├── retrieval/               # dense, BM25, hybrid (RRF)
│   ├── generation/              # prompt, LLM adapter, citation validator
│   ├── guardrails/              # PII, injection, out-of-scope gate
│   └── evaluation/              # Recall, Precision, MRR, nDCG, Hit Rate, quality gate
│
├── backend/                     # FastAPI app, DB models, migrations, tests
├── frontend/                    # React RTL single-page UI
├── scripts/                     # inspect_dataset, build_corpus, evaluate_*, promote_index, check_encoding
├── mlops/                       # reports, baselines, experiment tracking
├── deployment/                  # production compose, monitoring configs
├── data/processed/              # passages.jsonl, index_manifest.json
├── tests/                       # AI-core unit tests
├── docs/                        # architecture, security review, weaknesses, experiments
│
├── params.yaml                  # dataset revision, embedder, top-k, thresholds
├── dvc.yaml                     # data → index → evaluate pipeline
├── docker-compose.yml
├── pyproject.toml
├── .env.example
└── README.md
```

</details>

---

## 🗂️ Dataset & Preprocessing

**Dataset:** ArabicRAGB, an Arabic RAG benchmark covering five dialects with about 13K records (train 10,530 · test 2,633), pinned by Hugging Face commit SHA.

| ⚠️ Property | What it means for this project |
|---|---|
| **Synthetic relevance** | A query's relevant passage is its own `passage_id`. There are no human judgments, and multi-hop queries point to one passage only. |
| **Precision ceiling** | Precision@K can never exceed 1/K (0.20 at K=5), so Recall and MRR are the main metrics. |
| **No page numbers** | The UI never displays any. |
| **No dev split** | A deterministic dev subset is carved from train. The test split is only used for the final run (`--final`). |
| **Corpus choice** | Passages from train and test are indexed (`corpus_splits`); evaluation uses test queries only. |

### 🧹 Preprocessing

- ✅ Unicode and encoding repair, plus a diagnostic for mojibake such as `Ø§Ù…` (`scripts/check_encoding.py`)
- ✅ Normalization that keeps the original text and records its config version
- ✅ Deduplication by `passage_id`; conflicting texts are reported, not hidden
- ✅ Deep index validation: revision, preprocessing version, model, content hash, stored text vs. original, and a self-retrieval check

---

## 🚀 Installation & Setup

### Prerequisites

![Python](https://img.shields.io/badge/Python_3.11+-required-3776AB?style=flat-square&logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js_22-required-339933?style=flat-square&logo=node.js&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Desktop-required-2496ED?style=flat-square&logo=docker&logoColor=white)
![LLM](https://img.shields.io/badge/OpenAI--compatible_API_key-required-412991?style=flat-square)

### 1️⃣ Clone and install

```bash
git clone https://github.com/<your-username>/arabic-document-intelligence.git
cd arabic-document-intelligence
python -m venv .venv
```

<table>
<tr>
<td><b>🪟 Windows</b></td>
<td><b>🐧 Linux / 🍎 macOS</b></td>
</tr>
<tr>
<td>

```powershell
.venv\Scripts\Activate.ps1
pip install -e ".[ml,backend,dev]"
```

</td>
<td>

```bash
source .venv/bin/activate
pip install -e ".[ml,backend,dev]"
```

</td>
</tr>
</table>

### 2️⃣ Inspect the dataset and pin the revision

```bash
python scripts/inspect_dataset.py
```

Copy the printed **commit SHA** and check the license.

### 3️⃣ Configure

<table>
<tr>
<td><b>🪟 Windows</b></td>
<td><b>🐧 Linux / 🍎 macOS</b></td>
</tr>
<tr>
<td>

```powershell
Copy-Item .env.example .env
```

</td>
<td>

```bash
cp .env.example .env
```

</td>
</tr>
</table>

> [!IMPORTANT]
> Edit `.env`: set `DATASET_REVISION`, `POSTGRES_PASSWORD` and the LLM variables (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`). Put the same SHA in `params.yaml`.

### 4️⃣ Start the databases

```bash
docker compose config
docker compose up -d postgres qdrant
```

### 5️⃣ Build and index the corpus (once)

```bash
docker compose --profile init run --rm indexer
```

This downloads the pinned dataset, cleans and embeds the passages, stores them in Qdrant and writes `data/processed/index_manifest.json`. The first run is slow because the embedding model is downloaded.

### 6️⃣ Run backend and frontend

```bash
docker compose up --build -d backend frontend
curl http://localhost:8000/api/v1/ready
```

`"status": "ready"` means everything works. If you get `not_ready`, the `checks` field says why (database, empty index or LLM not configured).

| Service | URL |
|---|---|
| 🌐 Web app | `http://localhost:8080` |
| 🔌 Backend API | `http://localhost:8000` |
| 📖 Swagger docs | `http://localhost:8000/docs` |

<details>
<summary><b>Frontend development without Docker</b></summary>

```bash
cd frontend
npm install
npm run typecheck && npm test
npm run dev          # http://localhost:5173
```

The dev server proxies `/api` to `localhost:8000`, so the backend must be running.

</details>

---

## ⚙️ Environment Variables

| Variable | Meaning |
|---|---|
| `DATASET_REVISION` | Pinned ArabicRAGB commit SHA |
| `LLM_BASE_URL` · `LLM_API_KEY` · `LLM_MODEL` | OpenAI-compatible LLM provider |
| `POSTGRES_PASSWORD` | Database password |
| `CORS_ORIGINS` | Allowed frontend origins (comma separated) |
| `ENVIRONMENT` | `development` or `production` (production enables stricter config checks) |
| `MLFLOW_TRACKING_URI` | MLflow server, e.g. `http://localhost:5000` |

See `.env.example` for the full list.

---

## 🔌 API Reference

### `GET /api/v1/ready`

Returns `ready` only when the database, the Qdrant index and the LLM configuration are all usable.

### `POST /api/v1/ask`

> The route name is an example. Use the exact path shown in `http://localhost:8000/docs`.

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "..."}'
```

```json
{
  "answer": "… [S1]",
  "sources": [{ "alias": "S1", "passage_id": "…", "text": "…" }],
  "in_scope": true
}
```

When the data does not contain the answer: the out-of-scope message, `"sources": []` and `"in_scope": false`.

---

## 📊 Evaluation

> [!NOTE]
> **No measured results yet.** Every number below must come from a real run on ArabicRAGB. Nothing is reported until then.

Run one change at a time and keep the reports:

```bash
# 1. baseline on the dev split
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --split dev --mode dense --no-normalize-query

# 2. the same with query normalization
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --split dev --mode dense

# 3. other embedders, then BM25 and hybrid
python scripts/evaluate_retrieval.py --embedder BAAI/bge-m3 --split dev
python scripts/evaluate_retrieval.py --embedder <model> --split dev --mode hybrid

# 4. generation quality (needs LLM key + Qdrant)
python scripts/evaluate_generation.py --embedder <model> --n 50

# 5. final run, once only
python scripts/evaluate_retrieval.py --embedder <best> --split test --final
```

| Metric | Description |
|---|---|
| **Recall@K** | Share of relevant passages found in the top K. |
| **Precision@K** | Share of the top K that are relevant (capped at 1/K here). |
| **MRR** | Mean Reciprocal Rank of the first relevant result. |
| **nDCG@K** | Normalized Discounted Cumulative Gain. |
| **Hit Rate** | Share of queries with the gold passage in the top K. |
| **Per-dialect / per-complexity** | Breakdowns saved with each report. |
| **Faithfulness / Answer Relevancy** | LLM-judge generation checks (plus human review). |

### Results table (fill from `mlops/reports/`)

| Experiment | Recall@5 | Recall@10 | MRR | nDCG@10 | Hit Rate |
|---|---|---|---|---|---|
| Dense, raw query | – | – | – | – | – |
| Dense, normalized query | – | – | – | – | – |
| BGE-M3 | – | – | – | – | – |
| Hybrid (BM25 + RRF) | – | – | – | – | – |

Each run also writes a `_failures.jsonl` file with the gold passage's rank, which is the starting point for failure analysis by dialect.

---

## 🔁 MLOps & CI/CD

```mermaid
flowchart LR
    PR([Pull Request]) --> CI[🧪 CI<br/>lint · tests · secret scan]
    CI --> M[Merge to main]
    M --> T[🏷️ Tag vX.Y.Z]
    T --> B[🐳 Build + scan images]
    B --> S[🟡 Staging<br/>/ready check]
    S --> A{👤 Manual approval}
    A --> P([🟢 Production])
    P -. rollback workflow .-> S
```

| Tool | Role in this project |
|---|---|
| **GitHub Actions** | CI on every PR; tagged releases build images, deploy to staging, then wait for approval before production. |
| **DVC** | `dvc repro` runs data → index → evaluate and tracks params and metrics. The dataset stays on Hugging Face and Qdrant is not tracked by DVC. |
| **MLflow** | Compares experiments (embedder, dense vs. hybrid, reranker). There is no trained model, so no model registry. |
| **Index promotion** | `scripts/promote_index.py` validates a new collection and its quality, then switches the `arabicragb_live` alias. Rollback is one alias change; the old index is never deleted. |
| **Monitoring** | Prometheus and Grafana configs in `deployment/`. |

```bash
dvc repro
dvc exp run -S eval.mode=hybrid
docker compose --profile mlops up -d mlflow
git tag v0.1.0 && git push origin v0.1.0
```

> [!TIP]
> In GitHub, create the `staging` and `production` environments and enable **Required reviewers** on production. That is the manual approval step. Details: `docs/mlops/production-pipeline.md`.

---

## 🔒 Security & Reliability

| 🛡️ Mechanism | Details |
|---|---|
| **No accounts, no uploads** | The app exposes only question answering over the fixed dataset. |
| **Guardrails** | Input length, PII and prompt-injection checks before any retrieval. |
| **Rate limiting** | Configurable; currently in-process only. |
| **Untrusted context** | Retrieved passages are escaped and treated as untrusted input. |
| **Citation enforcement** | Invented source IDs never reach the user. |
| **Secrets** | Kept in environment variables and never written to logs or errors. |
| **Production config guard** | The backend refuses to start with unsafe production settings. |
| **Safe promotion** | A failed quality gate leaves production untouched. |

---

## 🧪 Testing

```bash
python -m unittest discover -s tests -t .
python -m unittest discover -s backend/tests -t .
cd frontend && npm run typecheck && npm test
```

The unit tests use synthetic data and need no network, Qdrant or LLM. Integration, end-to-end and performance tests are still to do.

---

## 🧠 Design Decisions

- 📄 Only **passages** are indexed; evaluation questions are kept out of the index to reduce leakage.
- 🧹 The query is normalized exactly like the indexed passages, so dialect queries with diacritics are not penalized.
- 🏷️ The LLM sees `S1..Sn`, never raw IDs, so citations can be verified and invented ones removed.
- 🛑 The out-of-scope gate runs **before** generation, which saves cost and prevents hallucinated answers.
- 🧪 Hybrid retrieval and the reranker are added only if an experiment shows a gain.
- 🔒 The test split is untouched until one final run with `--final`.

---

## ⚠️ Known Limitations

- Relevance labels are synthetic, so retrieval metrics only approximate real quality.
- Dialects, especially Maghrebi, are expected to be weaker; check the failure files per dialect.
- Follow-up questions are not yet rewritten using conversation history.
- Dependence on one LLM provider; no fallback yet.
- The rate limiter is in-process; use Redis for multiple backend instances.
- No automated backups or alerting rules yet.
- Arabic only, and ArabicRAGB is the only knowledge source.

---

## 🔮 Future Improvements

- [ ] Run the full pipeline locally and fix first-run issues
- [ ] Measure the baseline and set the quality-gate threshold
- [ ] Build a small human-reviewed golden set (100–200 questions)
- [ ] Dialect query rewriting to MSA
- [ ] Follow-up question rewriting from chat history
- [ ] Reranker and hybrid retrieval evaluation
- [ ] Fallback LLM provider and Redis rate limiting
- [ ] Qdrant snapshots, PostgreSQL backups and Prometheus alerts

---

## 👥 Team

| Member | Area |
|---|---|
| Member 1 | Dataset and Arabic preprocessing |
| Member 2 | Embeddings and Qdrant |
| Member 3 | Retrieval and context building |
| Member 4 | Generation, citations and evaluation |

<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-<your--username>-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/<your-username>)

⭐ **If you like this project, give it a star!** ⭐

**Built with Python, FastAPI, React, Qdrant and Arabic RAG.**

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:2c5364,50:203a43,100:0f2027&height=120&section=footer" alt="footer" width="100%"/>

</div>

# Arabic Document Intelligence Platform (ADIP) — Arabic RAG Question Answering

Ask a question in Arabic (Modern Standard or dialect) and get an answer that is grounded in the **ArabicRAGB** benchmark passages, with the sources shown next to it. If the question is outside the data, the assistant says so instead of guessing. No login, no uploads: open the page and ask.

> Graduation project — Level 2 Summer Training (RAG track).

## Contents

[Architecture](#architecture) · [Tech stack](#tech-stack) · [Project structure](#project-structure) · [Domain & data](#domain--data) · [Setup](#setup) · [Environment variables](#environment-variables) · [API reference](#api-reference) · [Evaluation results](#evaluation-results) · [MLOps](#mlops) · [Testing](#testing) · [Docker](#run-everything-with-docker) · [Limitations](#limitations)

## Architecture

How a question is answered:

1. **Guardrails** — the question is checked (length, PII, prompt-injection patterns, rate limit).
2. **Cache** — a repeated question returns the stored answer without calling the LLM.
3. **Normalize + embed** — the question is normalized exactly like the indexed passages, then embedded.
4. **Retrieve** — the top-K closest passages are fetched from Qdrant (dense search; hybrid BM25 + RRF is available and enabled only if the experiments show it helps).
5. **Out-of-scope gate** — if even the best passage is too far away, the assistant answers that the question is outside the data. **No LLM call is made.**
6. **Generate** — the passages are given to the LLM as sources `S1..Sn` and the model must answer only from them and cite `[S1]`.
7. **Citation enforcer + grounding check** — unknown citations are stripped; an answer with no valid citation is replaced by the "insufficient evidence" message.
8. **Tracer** — latency, token usage and the retrieved passage IDs are logged for every request.

Sources use aliases (`S1..Sn`); the backend maps them back to the real `passage_id`, so the model can never invent a source.

## Tech stack

| Layer | Technology |
|---|---|
| Dataset | ArabicRAGB (Hugging Face), pinned by commit SHA |
| Preprocessing | Custom Arabic normalization (original text is always kept) |
| Embeddings | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` by default; BGE-M3 and e5 are evaluated as alternatives |
| Vector store | Qdrant (cosine distance) |
| LLM | Any OpenAI-compatible API, configured by environment variables |
| Backend | FastAPI, Uvicorn |
| Frontend | React (RTL, Arabic UI), single question page |
| Database | PostgreSQL (feedback / logs) |
| MLOps | DVC, MLflow, GitHub Actions, Prometheus + Grafana |
| Packaging | Docker Compose |

## Project structure

```
arabic-document-intelligence/
├── README.md
├── pyproject.toml
├── params.yaml                  # dataset revision, embedder, top-k, thresholds
├── dvc.yaml                     # data → index → evaluate pipeline
├── docker-compose.yml
├── .env.example
├── ai/                          # dependency-free RAG core
│   ├── preprocessing/           # Arabic normalization, corpus cleaning
│   ├── indexing/                # embeddings, Qdrant adapter, index validation
│   ├── retrieval/               # dense, BM25, hybrid (RRF)
│   ├── generation/              # prompt, LLM adapter, citation validator
│   ├── guardrails/              # PII, injection, out-of-scope gate
│   └── evaluation/              # Recall, Precision, MRR, nDCG, Hit Rate, quality gate
├── backend/                     # FastAPI app, DB models, migrations, tests
├── frontend/                    # React RTL single-page UI
├── scripts/                     # inspect_dataset, build_corpus, evaluate_*, promote_index, check_encoding
├── mlops/                       # reports, baselines, experiment tracking
├── deployment/                  # production compose, monitoring configs
├── data/processed/              # passages.jsonl, index_manifest.json
├── tests/                       # AI-core unit tests
└── docs/                        # architecture, security review, weaknesses, experiments, team docs
```

## Domain & data

**Dataset:** ArabicRAGB — an Arabic RAG benchmark covering five dialects, about 13K records (train 10,530 · test 2,633).

Things that matter for how the system is built and evaluated:

- **Relevance labels are synthetic.** Each query's relevant passage is its own `passage_id`; there are no human judgments, and multi-hop queries point to only one passage. Because of this, Precision@K can never exceed 1/K, so Recall and MRR are the main metrics.
- **No page numbers** exist in the data, so the UI never shows any.
- **No dev split** in the dataset card: a deterministic dev subset is carved from train. The test split is used only for the final evaluation (`--final`).
- **Corpus:** passages from both train and test are indexed (configurable in `corpus_splits`), and evaluation uses test queries only. Numbers are therefore not directly comparable with the dataset card's own example.

### Preprocessing

- Unicode and encoding repair, plus a diagnostic (`scripts/check_encoding.py`) for mojibake such as `Ø§Ù…`.
- Normalization that keeps the original text, does not rewrite dialect words, and records its config version.
- Deduplication by `passage_id`; conflicting texts are reported, not hidden.
- Index validation (`validate_index_deep`): revision, preprocessing version, model, content hash, stored text vs. original, and a self-retrieval check.

## Setup

**Prerequisites:** Python 3.11+, Node.js 22, Docker Desktop, an OpenAI-compatible LLM API key, internet access for the first run.

```bash
# 1. environment
unzip adip.zip && cd arabic-document-intelligence
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[ml,backend,dev]"

# 2. check the dataset and pin the revision
python scripts/inspect_dataset.py  # copy the commit SHA and verify the license

# 3. configuration
cp .env.example .env               # Windows: Copy-Item .env.example .env
# edit .env: DATASET_REVISION, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, POSTGRES_PASSWORD
# put the same SHA in params.yaml

# 4. services
docker compose up -d postgres qdrant

# 5. build + index the corpus (once)
docker compose --profile init run --rm indexer

# 6. backend and frontend
docker compose up --build -d backend frontend
curl http://localhost:8000/api/v1/ready      # must report "status": "ready"
```

Open **http://localhost:8080** and ask a question in Arabic.

Frontend development without Docker:

```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

## Environment variables

| Variable | Meaning |
|---|---|
| `DATASET_REVISION` | Pinned ArabicRAGB commit SHA |
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | OpenAI-compatible LLM provider |
| `POSTGRES_PASSWORD` | Database password |
| `CORS_ORIGINS` | Allowed frontend origins (comma separated) |
| `ENVIRONMENT` | `development` or `production` (production enables stricter config checks) |
| `MLFLOW_TRACKING_URI` | MLflow server, e.g. `http://localhost:5000` |

See `.env.example` for the complete list.

## API reference

Interactive docs: `http://localhost:8000/docs`.

### `GET /api/v1/ready`

Reports `ready` only when the database, the Qdrant index and the LLM configuration are all usable; otherwise `not_ready` with a `checks` field that says why.

### `POST /api/v1/ask`

> Route name shown as an example: use the exact path from `/docs` in your build.

```bash
curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "..."}'
```

Response shape (content illustrative):

```json
{
  "answer": "… [S1]",
  "sources": [{"alias": "S1", "passage_id": "…", "text": "…"}],
  "in_scope": true
}
```

If the data does not contain the answer, the API returns the out-of-scope message with `"sources": []` and `"in_scope": false`.

## Evaluation results

**No measured results yet.** Every number must come from a real run on ArabicRAGB; none are reported until then.

Run, one change at a time:

```bash
# baseline (dev split only)
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --split dev --mode dense --no-normalize-query
# with query normalization
python scripts/evaluate_retrieval.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 --split dev --mode dense
# other embedders, then BM25 / hybrid
python scripts/evaluate_retrieval.py --embedder BAAI/bge-m3 --split dev
python scripts/evaluate_retrieval.py --embedder <model> --split dev --mode hybrid
# generation (needs LLM key + Qdrant)
python scripts/evaluate_generation.py --embedder <model> --n 50
# final, once
python scripts/evaluate_retrieval.py --embedder <best> --split test --final
```

Each run writes a report and a `_failures.jsonl` file (with the gold passage's rank) to `mlops/reports/`.

| Experiment | Recall@5 | Recall@10 | MRR | nDCG@10 | Hit Rate |
|---|---|---|---|---|---|
| Dense, raw query | – | – | – | – | – |
| Dense, normalized query | – | – | – | – | – |
| BGE-M3 | – | – | – | – | – |
| Hybrid (BM25 + RRF) | – | – | – | – | – |

Breakdowns by dialect and by query complexity are saved with each report.

## MLOps

| Tool | Role in this project |
|---|---|
| **DVC** | `dvc repro` runs data → index → evaluate; tracks params and metrics. The dataset itself stays on Hugging Face; Qdrant is not tracked by DVC. |
| **MLflow** | Compares experiments (embedder, dense vs. hybrid, reranker). There is no trained model, so no model registry is needed. |
| **GitHub Actions** | CI on every PR (lint, AI/backend/frontend tests, secret and dependency scan); tagged releases build images, deploy to staging, then wait for manual approval before production. |
| **Index promotion** | `scripts/promote_index.py` validates a new collection and its quality against the baseline, then switches the `arabicragb_live` alias. Rollback is one alias change; the old index is never deleted. |
| **Monitoring** | Prometheus + Grafana configs in `deployment/`. |

```bash
dvc repro
dvc exp run -S eval.mode=hybrid
docker compose --profile mlops up -d mlflow
git tag v0.1.0 && git push origin v0.1.0
```

Details: `docs/mlops/production-pipeline.md`.

## Testing

```bash
python -m unittest discover -s tests -t .
python -m unittest discover -s backend/tests -t .
cd frontend && npm run typecheck && npm test
```

The unit tests use synthetic data and need no network, Qdrant or LLM. Integration, end-to-end and performance tests are still to do.

## Run everything with Docker

```bash
docker compose up -d postgres qdrant
docker compose --profile init run --rm indexer
docker compose up --build -d backend frontend
```

For production use the production compose file in `deployment/` (migrations run as a separate `migrate` service).

## Limitations

- Relevance labels are synthetic, with one relevant passage per query, so retrieval metrics are an approximation of real quality.
- Dialects, especially Maghrebi, are expected to be weaker; check `_failures.jsonl` per dialect before choosing fixes.
- Follow-up questions are not yet rewritten using the conversation history.
- The system depends on one LLM provider; there is no fallback provider yet.
- The rate limiter is in-process only (use Redis if you run several backend instances).
- There are no automated backups or alerting rules yet.
- Arabic only; the fixed ArabicRAGB dataset is the only knowledge source.

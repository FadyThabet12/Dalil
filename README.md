# Arabic Document Intelligence Platform (ADIP)
Arabic question answering with Retrieval-Augmented Generation over the **fixed ArabicRAGB corpus**. No user uploads, no LLM fine-tuning.

> **Read [STATUS.md](STATUS.md) first.** It lists exactly what was executed and verified versus written-but-unrun. No evaluation results exist yet, so none are claimed here.

## 1-3. Overview, problem, objectives
Users ask Arabic questions; the system retrieves passages from a fixed benchmark corpus, asks an LLM for an answer grounded in them, validates every citation, and lets the user inspect the evidence. Goal: a reproducible, measurable, secure Arabic RAG baseline.

## 4. Features
JWT auth · conversation history · cited answers with source inspection panel · insufficient-evidence handling · feedback · admin dashboard (real data only) · Arabic RTL responsive UI · offline evaluation (Recall/Precision/MRR/nDCG@K + generation checks) · DVC/MLflow-ready tracking · Prometheus/Grafana.

## 5-7. Dataset
[HeshamHaroon/ArabicRAGB](https://huggingface.co/datasets/HeshamHaroon/ArabicRAGB): synthetic (query, passage) records; train/test splits; fields in `docs/ai/dataset-schema.md`. **Revision: NOT PINNED YET** (needs internet: `python scripts/inspect_dataset.py`). License not confirmed.

## 8-9. Architecture & RAG workflow
See `docs/architecture/diagrams.md` (system, offline pipeline, online workflow, DB schema, deployment, ownership). Modular monolith: `ai/` (stdlib-only RAG core) + `backend/` (FastAPI) + `frontend/` (React) + offline scripts.

## 10. Four-member organisation
`docs/team/` : Member 1 dataset+Arabic NLP · 2 embeddings+Qdrant · 3 retrieval+context · 4 generation+citations+evaluation. Contracts: `ai/contracts.py`. Issue/PR templates in `.github/`.

## 11-12. Stack & structure
React/TS/Vite/Tailwind/TanStack Query · FastAPI/SQLAlchemy/Alembic/PostgreSQL · sentence-transformers/Qdrant · DVC/MLflow/GitHub Actions/Prometheus/Grafana/Docker. Layout: `ai/ backend/ frontend/ scripts/ mlops/ deployment/ docs/ tests/`.

## 13-19. Setup & running
```
cp .env.example .env                       # fill secrets, LLM_*, DATASET_REVISION
pip install -e ".[ml,backend,dev]"
python scripts/inspect_dataset.py          # pin SHA
python scripts/build_corpus.py --revision <SHA>
docker compose up -d postgres qdrant
python scripts/index_corpus.py             # developer-only fixed-corpus indexing
alembic -c backend/alembic.ini upgrade head
uvicorn --factory backend.app.main:app_factory --reload
cd frontend && npm install && npm run dev
```
Docker route: `docs/deployment/deployment.md`.

## 20. API
`docs/api/api.md`.

## 21-22. Evaluation
Methodology and integrity rules in `docs/mlops/mlops.md`. **Results: none yet.** Run `scripts/evaluate_retrieval.py` / `evaluate_generation.py`.

## 23-24. MLOps & deployment
`docs/mlops/mlops.md`, `docs/deployment/deployment.md`, `.github/workflows/`.

## 25. Security
`docs/security/security-review.md`.

## 26. Limitations
Synthetic relevance (no human judgments); multi-hop under-credited; no page numbers in the data; Docker/Postgres/Qdrant/LLM/frontend build paths untested; see STATUS.md.

## 27. Future work
Run real evaluations and set baselines; compare BGE-M3 and rerankers; hybrid retrieval; Ragas judge runs; Redis rate limiting; httpOnly-cookie auth; integration/E2E tests; cloud rollout.

Core tests (no dependencies except PyJWT/numpy): `python -m unittest discover -s tests -t . && python -m unittest discover -s backend/tests -t .`

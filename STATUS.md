# STATUS: honest account of this delivery

## Executed and passing (build sandbox, offline)
- `python -m unittest discover -s tests -t .` → **55 tests OK**
- `python -m unittest discover -s backend/tests -t .` → **21 tests OK**
- Offline CLI smoke run (`evaluate_retrieval.py --embedder hashing` on synthetic data) worked end to end; the test-split lock blocked `--split test` without `--final`; `quality_gate.py` reported "NO BASELINE". Smoke outputs were deleted. **They are not results.**
- `frontend/src/utils/citations.ts` verified with Node (3 assertions). All frontend files pass a syntax-only `tsc` parse (0 syntax errors).

Covered by tests: Arabic normalisation, validation, dedupe + conflict reporting, split policy, corpus report, indexing/idempotency/drift, retrieval/rerank hook/min-score, metrics, context builder, citations (invented ids stripped), prompt escaping + injection flags, orchestrator paths, LLM adapter vs local stub server, numpy store parity, generation-eval metrics, quality gate, tracker fallback, scrypt, JWT (expiry, tamper, alg=none), rate limiter, auth/chat/feedback/sources/admin services incl. ownership isolation, source-rank/alias alignment, scope guards (no upload/fine-tune code, no secrets, no document tables).
All fixtures are SYNTHETIC. **No measurement on ArabicRAGB exists.**

## Written but NEVER executed here
FastAPI app/routes/deps, Pydantic schemas, SQLAlchemy ORM + `SqlRepo`, Alembic migration, `QdrantVectorStore`, `SentenceTransformerEmbedder`, `CrossEncoderReranker` default model path, Hugging Face loader, `inspect_dataset.py`, `index_corpus.py`, `evaluate_generation.py`, MLflow path, Ragas wrapper, the whole React app (no `npm install`/typecheck/vitest/build), Dockerfiles, docker-compose, nginx, Prometheus/Grafana configs, GitHub Actions workflows, DVC pipeline. Expect small integration bugs on first run.

## Not done
Dataset inspection on the real data (SHA, license, quality report, EDA notebook); embedding comparison; any real metric/baseline; Ragas runs; integration, E2E and performance tests; audit-log table; cloud deployment; `package-lock.json`; verifying ruff passes (config set, not run).

## Needs external access
Dataset SHA/license (internet) · LLM key · Docker · PostgreSQL · Qdrant · npm registry.

## First steps for the team
1. `pip install -e ".[ml,backend,dev]"`, run `scripts/inspect_dataset.py`, pin SHA.
2. Run unit suites; fix anything environment-specific.
3. `docker compose config`, bring up postgres/qdrant, build corpus, index, migrate, start backend, `npm install && npm run typecheck && npm test`.
4. Run retrieval evaluations on dev, set baselines, then generation evaluation with a real LLM.

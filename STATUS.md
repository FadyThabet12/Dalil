# STATUS: honest account of this delivery

## Review, redesign and integration round (latest)
Full detail and every open item: [`docs/remaining-issues.md`](docs/remaining-issues.md).

**Executed in the review sandbox (Linux, Python 3.12, Node 22):**
- `ruff check ai backend tests scripts mlops` (ruff 0.8.6, config in `pyproject.toml`): clean.
- `python -m pytest -q`: **190 passed, 4 skipped** (the 4 are live-Qdrant tests, skipped without `QDRANT_URL`). New this round: 16 HTTP-level FastAPI tests (`backend/tests/test_public_app.py`: routing, 422/429/503 envelopes, CORS, metrics auth, proxy-header handling, production config guard, response shape vs. the frontend types).
- `QDRANT_URL=... pytest tests/integration`: **4 passed against a real Qdrant 1.12.4 server** (binary, same version as compose): indexing, idempotent re-index, deep validation, retrieval, dimension guard, chunk point ids, alias promote/blocked-promote/rollback.
- `frontend`: `npm run typecheck`, `npm run lint`, `npm test` (**27 passed**), `npm run build`: all clean; clean-room `npm ci` + build from the new lockfile; `npm audit --omit=dev`: 0 vulnerabilities.
- Full stack without Docker: real `app_factory` + `from_env` + real Qdrant + hybrid retrieval + HTTP LLM client + real nginx serving the built frontend and proxying `/api`. Substitutions: hashing embedder, local stub LLM, 18-passage SYNTHETIC corpus. Checked `/ready`, `/examples`, `/ask`, security headers, SPA fallback, per-client rate limiting.
- Real headless Chromium (158): screenshots at 1344/820/390/320 px in light and dark, zero console/CSP errors, fonts loaded, no horizontal overflow at 320 px, display modes, citation-chip jump, theme persistence before first paint, hash navigation, WCAG contrast calculation.

**Not executed:** Docker (build/compose), the real dataset and embedding model, a real LLM, GitHub Actions, any answer-quality measurement. **Nothing under `data/` was touched.** See `docs/remaining-issues.md`.

**Frontend redesign:** reference-style RTL page (nav, centred logo/headline, glass question box with mic + display-mode chips + counter, dark mode, responsive); `/api/v1` contract unchanged (`{question}` in, same response out); citations, sources, feedback preserved.

---
## Earlier rounds (historical; statements below predate this round)

## Executed and passing (build sandbox, offline)
- `python -m unittest discover -s tests -t .` → **109 tests OK**
- `python -m unittest discover -s backend/tests -t .` → **109 tests OK**
- Offline CLI smoke run (`evaluate_retrieval.py --embedder hashing` on synthetic data) worked end to end; the test-split lock blocked `--split test` without `--final`; `quality_gate.py` reported "NO BASELINE". Smoke outputs were deleted. **They are not results.**
- `frontend/src/utils/citations.ts` verified with Node (3 assertions). All frontend files pass a syntax-only `tsc` parse (0 syntax errors).

Covered by tests: Arabic normalisation, validation, dedupe + conflict reporting, split policy, corpus report, indexing/idempotency/drift, retrieval/rerank hook/min-score, metrics, context builder, citations (invented ids stripped), prompt escaping + injection flags, orchestrator paths, LLM adapter vs local stub server, numpy store parity, generation-eval metrics, quality gate, tracker fallback, scrypt, JWT (expiry, tamper, alg=none), rate limiter, auth/chat/feedback/sources/admin services incl. ownership isolation, source-rank/alias alignment, scope guards (no upload/fine-tune code, no secrets, no document tables).
All fixtures are SYNTHETIC. **No measurement on ArabicRAGB exists.**

## Branding (latest)
Project renamed **Dalil (دليل)**: designed README, brand assets in `docs/assets/` (banner, logo, divider; validated as XML but NOT visually previewed here), favicon + hero in the React page. Metric names keep the `adip_` prefix on purpose (stable dashboards/alerts).

## Public-mode + hardening round
Built and unit-tested (synthetic data only): strong corpus cleaning + quality policy + corpus data-gate; guardrails (PII mask, injection block); answer cache; tracer with tokens/cost; sentence-level grounding check; scope gate with data-driven calibration (`calibrate_scope.py`); prompt v2; statuses/messages (out_of_scope / insufficient_evidence / unsafe); golden-set sampler + end-to-end RAG metrics; public stateless `PublicAskService`. Written but UNRUN: FastAPI public app, the new React page (syntax-parsed only), compose without a database, alert rules, DVC golden/calibration stages. The login/conversation/admin backend is preserved as legacy and not served. **Scope gate is OFF until you run calibration; grounding/cleaning thresholds are untuned defaults.** Old tests whose expectations had to change: the model-declined message/status and the prompt-version literal (the new behaviour is the requirement).

## Audit round
See `docs/technical_audit.md`. Fixed: query/passage normalisation mismatch in retrieval; `validate_index` gaps (now `validate_index_deep`); added Hit Rate, per-dialect/complexity metrics, failed-query capture, BM25 + RRF hybrid (eval script only, NOT wired into backend), encoding diagnostics (`scripts/check_encoding.py`), embedder query/passage prefixes, never-overwritten experiment files. Frontend Docker build no longer needs a lockfile. **Still unmeasured:** baseline, model comparison, hybrid/rerank gains, dialect failures, generation quality. Precision@K is capped at 1/K on this benchmark, so ">95% on every metric" is impossible by construction.

## Production pipeline (this update)
Added (all UNRUN except the promotion logic, covered by 3 unit tests): `release.yml` (tag → test → build/push GHCR → Trivy → staging → approved production), `rollback.yml`, `data-pipeline.yml` (dvc repro with Qdrant service), `security.yml`, Dependabot, composite deploy action, `deployment/compose/docker-compose.prod.yml` (one-shot migrate service), MLflow compose profile, params-driven `dvc.yaml`, blue/green index promotion via Qdrant alias (`scripts/promote_index.py`). YAML syntax parses; GitHub Actions semantics are unverified. Docs (Arabic): `docs/mlops/production-pipeline.md`, `docs/weaknesses-and-fixes.md`.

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

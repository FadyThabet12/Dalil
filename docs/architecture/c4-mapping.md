# Your C4 architecture applied to this project
The diagrams describe a Civil-Code PDF assistant. We kept the architecture and swapped the source: **the fixed ArabicRAGB dataset** (no PDF ingestion, no uploads). Week tags (W1-W5) are kept so you can map them to your course plan.

| C4 box | Week | Where it lives | Status |
|---|---|---|---|
| Data pipeline (parse -> clean, versioned, validated) | W1 | `ai/dataset/`, `ai/preprocessing/cleaning.py`, `ai/pipeline/build_corpus.py`, `corpus_gate.py`, `scripts/build_corpus.py` | built, unit-tested on synthetic data |
| Knowledge index (dense + keyword) | W2 | Qdrant (dense) + `ai/retrieval/bm25.py` (keyword) fused by `ai/retrieval/hybrid.py`; versioned collections + alias (`promote.py`) | built; hybrid gain **unmeasured** |
| Request handler | W2 | `backend/app/public_service.py`, `public_app.py` | service tested; FastAPI layer unrun |
| Guardrails (PII, injection, rate limits) | W5 | `ai/guardrails/checks.py` + `backend/app/security/ratelimit.py` | built, tested |
| Hybrid retriever | W2 | `ai/retrieval/hybrid.py` | built, tested |
| Reranker | W2 | `ai/reranking/cross_encoder.py` (optional; enable only if an experiment helps) | wrapper built; default model unrun |
| LLM client (swappable) | W2 | `ai/generation/llm.py` | built, tested vs local stub |
| Citation enforcer | W2 | `ai/generation/citations.py` + `ai/generation/grounding.py` | built, tested |
| Answer cache | W4 | `ai/orchestration/cache.py` (LRU+TTL, key includes index/prompt/config version) | built, tested; per-process (use Redis for >1 replica) |
| Tracer / Observability (traces, cost, drift, alerts) | W5 | `ai/observability/tracer.py`, `backend/app/core/metrics.py`, `deployment/monitoring/alerts.yml` | built; alerts unvalidated |
| Evaluation (golden set + metrics on every change) | W3 | `ai/evaluation/{golden,rag_eval,calibration}.py`, `scripts/{make_golden_set,evaluate_rag,calibrate_scope}.py`, CI `rag-evaluation.yml` | built; **no results yet** |
| CI/CD (test -> quality gate -> build -> deploy) | W5 | `.github/workflows/` | written, unrun |
| Containers (W4) | W4 | `docker-compose.yml`, Dockerfiles | written, unrun |

```mermaid
flowchart LR
  U[Browser: colorful Arabic page] --> API[RAG API]
  subgraph API[RAG API container]
    RH[Request handler + rate limit] --> GR[Guardrails: PII mask, injection] --> CA{Answer cache}
    CA -->|miss| HR[Hybrid retriever: dense + BM25 + RRF] --> RR[Reranker optional] --> SG{Scope gate: relevance + overlap}
    SG -->|in scope| LLM[LLM client] --> CE[Citation enforcer + grounding check] --> RH
    SG -->|out of scope| RH
    TR[Tracer: spans, tokens, cost] -.-> RH
  end
  HR --> KI[(Qdrant alias arabicragb_live)]
  LLM --> EXT[(LLM provider)]
  DP[Data pipeline batch job] --> KI
  TR --> OBS[Prometheus + Grafana + alerts]
  EV[Evaluation: golden set + gates] -. scores .-> API
  CI[CI/CD: test, gate, build, deploy] -. builds .-> API
```

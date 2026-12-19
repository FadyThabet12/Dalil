# Public API (`/api/v1`): no login. Abuse protection = per-IP rate limit + guardrails + length limits.
| Method & path | Notes |
|---|---|
| POST /ask `{question}` | returns `{status, answer, sources[], meta}`. `status` in answered/out_of_scope/insufficient_evidence/unsafe. Sources only when `answered` (`rank` == the `[S#]` in the answer; `cited` marks the ones actually used). 422 invalid input, 429 rate-limited, 503 LLM unavailable |
| GET /examples | real in-scope sample questions from the DEV split (empty if no corpus file) |
| POST /feedback `{rating: up/down, status}` | counted in metrics only; nothing personal stored |
| GET /health, GET /ready | ready = index non-empty; also reports `scope_gate` calibrated/uncalibrated and the retrieval mode |
| GET /metrics | Prometheus text, bearer `METRICS_TOKEN` |
Errors: `{"error": {"code", "message"}}`. The earlier login/conversation/admin API is preserved in `backend/app/legacy_main.py` and is not served.

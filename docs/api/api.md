# API (`/api/v1`). OpenAPI at `/docs` outside production.
Errors: `{"error": {"code": "...", "message": "..."}}` (400/401/403/404/409/422/429/503; 500 never leaks details).
| Method & path | Auth | Notes |
|---|---|---|
| POST /auth/register | none | email, full_name, password (8-128). Rate-limited per IP. Admin role only if email is in `ADMIN_EMAILS` |
| POST /auth/login | none | JSON body → `{access_token}`; identical error for unknown user/wrong password |
| GET /auth/me | JWT | |
| POST /chat/ask | JWT | `{question (≤1000), conversation_id?}`; rate-limited per user; 503 if LLM unavailable/unconfigured |
| GET /chat/conversations · GET/DELETE /chat/conversations/{id} | JWT | other users' ids return 404 |
| GET /sources/{passage_id} | JWT | real corpus fields only (no page numbers exist) |
| POST /feedback | JWT | rating ±1 on own assistant messages |
| GET /admin/metrics · /admin/rag-status · /admin/evaluation | JWT admin | real files/DB only; empty states are reported, never faked |
| GET /health · /ready | none | ready = PostgreSQL + non-empty Qdrant collection + LLM configured (else 503) |
| GET /metrics | bearer `METRICS_TOKEN` | Prometheus text; route templates only, no user content |

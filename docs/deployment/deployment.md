# Deployment (nothing here has been executed yet)
Local: `cp .env.example .env` (fill secrets, `DATASET_REVISION`, LLM_*), then
`docker compose up --build -d postgres qdrant` → `docker compose --profile init run --rm indexer` (builds corpus, embeds, indexes, writes manifest) → `docker compose up --build -d backend frontend` → open http://localhost:8080.
Monitoring: `echo -n "$METRICS_TOKEN" > deployment/monitoring/metrics_token`, then `--profile monitoring up -d` (Grafana :3000, Prometheus :9090; all bound to 127.0.0.1).
Production: set `ENVIRONMENT=production` (the app refuses to boot with weak JWT_SECRET, wildcard CORS, missing DB/METRICS_TOKEN), terminate TLS in front of nginx, use a managed PostgreSQL, pin the Qdrant image, restrict Qdrant/Grafana/Prometheus to private networks, store secrets in the platform secret manager. Cloud-provider specifics are not written.
Known gaps: first request is slow while the embedding model loads; rate limiter is per-process (use Redis if you run >1 replica).

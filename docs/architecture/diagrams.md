# Diagrams

## System architecture
```mermaid
flowchart LR
  U[Browser: React RTL] -->|/api/v1| N[nginx] --> B[FastAPI]
  B --> PG[(PostgreSQL)]
  B --> Q[(Qdrant: fixed corpus)]
  B --> L[LLM API]
  P[Prometheus] -->|/metrics bearer| B
  G[Grafana] --> P
  OFF[Offline pipeline: build_corpus, index_corpus, evaluate_*] --> Q
```

## Offline dataset pipeline
```mermaid
flowchart TD
  A[ArabicRAGB @ pinned commit SHA] --> B[validate_records] --> C[Arabic normalise: original kept] --> D[dedupe by passage_id, report conflicts]
  D --> E[passages.jsonl + queries.jsonl + report.json] --> F[embed in batches] --> G[(Qdrant, deterministic point ids)] --> H[index_manifest.json + validate_index]
```

## Online RAG workflow
```mermaid
sequenceDiagram
  participant UI as React
  participant API as FastAPI
  participant R as Retriever
  participant Q as Qdrant
  participant L as LLM
  UI->>API: POST /chat/ask (JWT)
  API->>API: validate, rate-limit
  API->>R: retrieve(question)
  R->>Q: vector search top-K (+optional rerank)
  API->>API: build_context (dedupe, budget) + prompt (aliases S1..Sn, escaped passages)
  API->>L: generate
  API->>API: validate_citations (strip unknown), insufficient-evidence handling
  API->>API: persist conversation, message, sources
  API-->>UI: answer + sources (cited flag, rank == S number)
```

## Database schema
```mermaid
erDiagram
  USERS ||--o{ CONVERSATIONS : owns
  CONVERSATIONS ||--o{ MESSAGES : has
  MESSAGES ||--o{ RETRIEVED_SOURCES : shows
  MESSAGES ||--o{ USER_FEEDBACK : receives
  USERS ||--o{ USER_FEEDBACK : gives
```

## Deployment
```mermaid
flowchart LR
  subgraph compose
    FE[frontend nginx :8080] --> BE[backend :8000] --> PG[(postgres)]
    BE --> QD[(qdrant)]
    IDX[indexer: profile init] --> QD
    PR[prometheus] --> BE
    GR[grafana] --> PR
  end
  BE --> LLM[(external LLM API)]
```

## Ownership
```mermaid
flowchart LR
  M1[Member 1: dataset + Arabic NLP] -->|PreparedPassage| M2[Member 2: embeddings + Qdrant]
  M2 -->|index + VectorStore| M3[Member 3: retrieval + context]
  M3 -->|RetrievedPassage| M4[Member 4: LLM + citations + eval]
  M4 --> BE[Backend/Frontend integration: shared]
```

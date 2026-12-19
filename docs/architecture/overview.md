# Architecture
```mermaid
flowchart LR
  subgraph Offline
    A[ArabicRAGB @ pinned SHA] --> B[validate] --> C[Arabic normalise] --> D[unique passages] --> E[embed] --> F[(Qdrant)] --> G[index manifest + validation]
  end
  subgraph Online
    Q[Arabic question] --> API[FastAPI] --> QE[query embed] --> F
    F --> R[optional rerank] --> CB[context builder] --> L[LLM API] --> CV[citation validator] --> DB[(PostgreSQL)] --> UI[React]
  end
```
Modular monolith + separate offline pipeline. The AI core (`ai/`) is stdlib-only and framework-independent; the backend imports it.
Citations use short aliases (S1..Sn) in the prompt; the validator maps them back to real passage ids and strips anything unknown.

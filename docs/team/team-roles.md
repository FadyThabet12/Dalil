# Team roles (placeholders: no real identities assigned)
| Member | Component | Code ownership | Status of deliverables |
|---|---|---|---|
| Member 1 | Dataset + Arabic NLP | `ai/dataset/`, `ai/preprocessing/` | loader, validator, normaliser, passage prep, split policy, corpus report implemented + unit-tested on synthetic data; EDA notebook and real quality report pending |
| Member 2 | Embeddings + vector DB | `ai/embeddings/`, `ai/pipeline/indexing/`, `ai/retrieval/store.py`, `deployment/qdrant/` | interface, indexer, manifest, validation tested with in-memory store; real model + live Qdrant untested; model comparison pending |
| Member 3 | Retrieval + context | `ai/retrieval/retriever.py`, `ai/reranking/`, `ai/context/`, `ai/evaluation/retrieval_metrics.py` | retriever, metrics, context builder tested; retriever, metrics, context builder, CrossEncoder reranker wrapper (default model path unrun); Top-K / rerank experiments pending |
| Member 4 | Generation + citations + eval | `ai/generation/`, `ai/prompts/`, `ai/orchestration/` | LLM adapter, prompt, injection handling, citation validator, orchestrator tested with fakes; generation-eval logic tested; Ragas wrapper unrun; real LLM evaluation pending |

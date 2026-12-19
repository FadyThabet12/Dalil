# Workflow
Branches: main, develop, feature/dataset-engineering, feature/embeddings-qdrant, feature/retrieval-context, feature/llm-generation-evaluation, feature/backend-integration, feature/frontend, feature/mlops.
Commits: `<area>: <imperative summary>` (e.g. `retrieval: dedupe by passage id`). PRs need 1 review from another member and green CI (`pytest tests`). Never commit `.env`, keys, or raw data (use DVC). Do not edit another member's module without their review.

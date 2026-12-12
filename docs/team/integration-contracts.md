# Integration contracts: `ai/contracts.py` is the single source of truth
PreparedPassage (M1->M2), RetrievedPassage (M3->M4), GenerationRequest / GenerationResponse (M4), EvalQuery (M1->M3/M4).
Interfaces: `Embedder`, `VectorStore`, `Reranker`, `LLMClient` (Protocols). Changing a contract requires a PR approved by all four members.

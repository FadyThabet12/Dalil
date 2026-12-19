"""Assembles the production RAG engine (C4 containers) from parts. `build_orchestrator` is pure wiring (unit-tested with
fakes); `from_env` loads the heavy real components (sentence-transformers, Qdrant, LLM) and is NOT tested offline."""
from __future__ import annotations

import os
from typing import Mapping, Sequence

from ai.context.builder import ContextConfig
from ai.contracts import PreparedPassage
from ai.generation.llm import LLMClient
from ai.observability.tracer import Tracer
from ai.orchestration.cache import AnswerCache
from ai.orchestration.config import RAGConfig
from ai.orchestration.rag import RAGOrchestrator
from ai.retrieval.bm25 import BM25Index
from ai.retrieval.hybrid import HybridRetriever
from ai.retrieval.retriever import Retriever


def build_orchestrator(embedder, store, llm: LLMClient, passages: Sequence[PreparedPassage] | None = None,
                       mode: str = "hybrid", top_k: int = 5, config: RAGConfig | None = None,
                       cache: AnswerCache | None = None, tracer: Tracer | None = None, namespace: str = "",
                       reranker=None, price_in_per_m: float = 0.0, price_out_per_m: float = 0.0,
                       light_stem: bool = False) -> RAGOrchestrator:
    dense = Retriever(embedder, store, top_k=top_k, reranker=reranker if mode == "dense" else None,
                      candidate_k=top_k * 4 if (reranker and mode == "dense") else None)
    retriever = dense
    if mode == "hybrid":
        if not passages:
            raise ValueError("hybrid retrieval needs the prepared passages (data/processed/passages.jsonl)")
        bm = BM25Index([p.passage_id for p in passages], [p.normalized_text for p in passages], light_stem=light_stem)
        retriever = HybridRetriever(dense, bm, {p.passage_id: p for p in passages}, top_k=top_k,
                                    reranker=reranker, rerank_candidates=max(20, top_k))
    elif mode != "dense":
        raise ValueError("mode must be dense|hybrid")
    orch = RAGOrchestrator(retriever, llm, ContextConfig(max_passages=top_k), config=config, cache=cache,
                           cache_namespace=namespace, tracer=tracer,
                           price_in_per_m=price_in_per_m, price_out_per_m=price_out_per_m)
    orch.vector_store = store          # exposed for readiness checks
    return orch


def from_env(env: Mapping[str, str] | None = None, tracer: Tracer | None = None) -> tuple[RAGOrchestrator, dict]:
    """Returns (orchestrator, info) where info is safe to show on a status endpoint (no secrets)."""
    e = os.environ if env is None else env
    from ai.generation.llm import LLMConfig, OpenAICompatibleClient
    from ai.embeddings.base import SentenceTransformerEmbedder
    from ai.pipeline.io import read_passages
    from ai.retrieval.store import QdrantVectorStore
    llm_cfg = LLMConfig.from_env(e)
    if not (llm_cfg.model and llm_cfg.api_key):
        raise RuntimeError("LLM_MODEL / LLM_API_KEY are not configured")
    mode = e.get("RETRIEVAL_MODE", "hybrid")
    passages = read_passages(e.get("PASSAGES_PATH", "data/processed/passages.jsonl")) if mode == "hybrid" else None
    embedder = SentenceTransformerEmbedder(e.get("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"))
    store = QdrantVectorStore(e.get("QDRANT_URL", "http://qdrant:6333"), e.get("QDRANT_COLLECTION", "arabicragb_live"),
                              e.get("QDRANT_API_KEY") or None)
    cfg = RAGConfig.load(env=e)
    cache = AnswerCache(int(e.get("CACHE_MAX_ITEMS", "1000")), float(e.get("CACHE_TTL_S", "3600")))
    orch = build_orchestrator(embedder, store, OpenAICompatibleClient(llm_cfg), passages, mode, int(e.get("TOP_K", "5")), cfg,
                              cache, tracer, namespace=f"{e.get('QDRANT_COLLECTION', '')}|{embedder.model_id}",
                              price_in_per_m=float(e.get("LLM_PRICE_IN_PER_M", "0")),
                              price_out_per_m=float(e.get("LLM_PRICE_OUT_PER_M", "0")))
    return orch, {"retrieval_mode": mode, "embedding_model": embedder.model_id, "llm": llm_cfg.public_dict(),
                  "rag_config": cfg.public_dict(), "collection": e.get("QDRANT_COLLECTION", "arabicragb_live")}

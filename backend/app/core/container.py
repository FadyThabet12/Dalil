"""Wires settings, DB, vector store, RAG engine, limiters. Heavy imports are lazy.
UNTESTED offline (needs sqlalchemy, qdrant-client, sentence-transformers)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ai.context.builder import ContextConfig
from ai.generation.llm import LLMConfig, OpenAICompatibleClient
from ai.orchestration.rag import RAGOrchestrator
from ai.retrieval.retriever import Retriever
from backend.app.core.config import Settings
from backend.app.core.metrics import Metrics
from backend.app.security.ratelimit import RateLimiter


@dataclass
class Container:
    settings: Settings
    metrics: Metrics = field(default_factory=Metrics)
    session_factory: Any = None
    engine: Any = None
    store: Any = None
    rag: Any = None
    llm_cfg: LLMConfig = field(default_factory=LLMConfig)
    ask_limiter: RateLimiter | None = None
    auth_limiter: RateLimiter | None = None


def build_container(settings: Settings | None = None) -> Container:
    s = settings or Settings.from_env()
    problems = s.production_problems()
    if problems:
        raise RuntimeError("unsafe production config: " + "; ".join(problems))
    c = Container(settings=s, llm_cfg=LLMConfig.from_env())
    c.ask_limiter = RateLimiter(s.ask_rate_limit_per_min, 60)
    c.auth_limiter = RateLimiter(s.auth_rate_limit_per_min, 60)
    from backend.app.database.session import make_session_factory
    c.engine, c.session_factory = make_session_factory(s.database_url)
    from ai.retrieval.store import QdrantVectorStore
    c.store = QdrantVectorStore(s.qdrant_url, s.qdrant_collection, s.qdrant_api_key or None)
    if c.llm_cfg.model and c.llm_cfg.api_key:
        from ai.embeddings.base import SentenceTransformerEmbedder
        embedder = SentenceTransformerEmbedder(s.embedding_model)
        c.rag = RAGOrchestrator(Retriever(embedder, c.store, top_k=s.top_k),
                                OpenAICompatibleClient(c.llm_cfg), ContextConfig(max_passages=s.top_k))
    return c

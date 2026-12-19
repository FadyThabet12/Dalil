"""Default app: PUBLIC question box (no login, no database). Run: uvicorn --factory backend.app.main:app_factory
UNTESTED offline: needs fastapi + the real engine (sentence-transformers, Qdrant, LLM)."""
from __future__ import annotations

import os

from ai.observability.tracer import Tracer
from ai.orchestration.factory import from_env
from backend.app.core.config import Settings
from backend.app.core.metrics import Metrics
from backend.app.public_app import create_public_app
from backend.app.public_service import PublicAskService, load_examples, metrics_sink
from backend.app.security.ratelimit import RateLimiter


def app_factory():
    settings, metrics = Settings.from_env(), Metrics()
    rag, info = from_env(tracer=Tracer(sink=metrics_sink(metrics)))
    service = PublicAskService(rag, RateLimiter(settings.ask_rate_limit_per_min, 60), metrics)
    examples = load_examples(os.getenv("QUERIES_PATH", "data/processed/queries.jsonl"))
    return create_public_app(service, metrics, settings, rag, examples, info, os.getenv("TRUST_PROXY") == "1")

"""Public, stateless 'ask a question' service (no accounts, no database). Framework-free so it is unit-tested.
Abuse protection replaces login: per-client rate limiting + guardrails + length limits + cache."""
from __future__ import annotations

import json
import logging
from pathlib import Path

from ai.evaluation.golden import stratified_sample
from ai.evaluation.runner import select_queries
from ai.generation.llm import LLMError
from ai.pipeline.io import read_queries
from backend.app.core.metrics import Metrics
from backend.app.domain import RateLimited, UpstreamUnavailable, ValidationFailed
from backend.app.security.ratelimit import RateLimiter

log = logging.getLogger("adip.trace")


def metrics_sink(metrics: Metrics, logger: logging.Logger | None = log):
    """Tracer sink: span durations -> Prometheus; one structured log line per request (no question/answer text)."""
    def sink(trace) -> None:
        for name, secs in trace.spans.items():
            metrics.observe("adip_span_seconds", secs, span=name)
        if logger:
            logger.info(json.dumps({"event": "trace", **trace.summary()}, ensure_ascii=False, default=str))
    return sink


def load_examples(queries_path: str, n: int = 6) -> list[str]:
    """Real in-scope sample questions from the DEV split (deterministic, stratified by dialect/complexity)."""
    p = Path(queries_path)
    if not p.is_file():
        return []
    try:
        return [q.query for q in stratified_sample(select_queries(read_queries(p), "dev"), n)]
    except Exception:
        return []


class PublicAskService:
    def __init__(self, rag, limiter: RateLimiter, metrics: Metrics, max_chars: int = 1000):
        self.rag, self.limiter, self.m, self.max_chars = rag, limiter, metrics, max_chars

    def ask(self, question: str, client_key: str) -> dict:
        try:
            self.limiter.check(client_key)
        except RateLimited:
            self.m.inc("adip_rate_limited_total")
            raise
        q = (question or "").strip()
        if not q:
            raise ValidationFailed("question is empty")
        if len(q) > self.max_chars:
            raise ValidationFailed("question too long")
        try:
            r = self.rag.answer(q)
        except LLMError:
            self.m.inc("adip_llm_errors_total")
            raise UpstreamUnavailable("answer generation is temporarily unavailable") from None
        except ValueError as e:
            raise ValidationFailed(str(e)) from None
        return self._respond(r)

    def _respond(self, r) -> dict:
        m, cached = self.m, bool(r.flags.get("cache_hit"))
        m.inc("adip_asks_total", status=r.status)
        total = r.timings.get("total_s")
        if total is not None:
            m.observe("adip_answer_seconds", total)
        top1 = (r.flags.get("signals") or {}).get("dense_top1")
        if top1 is not None:
            m.observe("adip_dense_top1", float(top1))                    # drift signal: mean relevance of the best hit
        g = r.flags.get("grounding")
        if g:
            m.observe("adip_grounding_score", g["score"])
        if getattr(self.rag, "cache", None) is not None:
            m.inc("adip_cache_total", result="hit" if cached else "miss")
        if not cached:                                                   # cached answers cost nothing
            for k, v in (r.response.token_usage or {}).items():
                m.inc("adip_llm_tokens_total", v, kind=k)
            m.inc("adip_llm_cost_usd_total", r.response.generation_metadata.get("cost_usd", 0.0) or 0.0)
        cited = set(r.response.cited_passage_ids)
        sources = []
        if r.status == "answered":                                       # refusals show no 'evidence'
            for p in r.sources:
                sources.append({"rank": p.rank, "passage_id": p.passage_id, "title": p.title, "text": p.text,
                                "score": round(p.score, 4), "cited": p.passage_id in cited,
                                "source_url": p.metadata.get("source_url"), "source_category": p.metadata.get("source_category")})
        g = g or {}
        return {"status": r.status, "answer": r.response.answer, "sources": sources,
                "meta": {"cached": cached, "latency_ms": int(1000 * (total or 0)), "trace_id": (r.trace or {}).get("trace_id"),
                         "model": r.response.generation_metadata.get("model"), "prompt_version": r.response.generation_metadata.get("prompt_version"),
                         "grounding_score": g.get("score"), "removed_sentences": g.get("removed_sentences", 0),
                         "pii_masked": r.flags.get("pii_masked", [])}}

    def feedback(self, rating: str, status: str) -> None:
        if rating not in ("up", "down"):
            raise ValidationFailed("rating must be 'up' or 'down'")
        if status not in ("answered", "out_of_scope", "insufficient_evidence", "unsafe"):
            raise ValidationFailed("unknown status")
        self.m.inc("adip_feedback_total", rating=rating, status=status)

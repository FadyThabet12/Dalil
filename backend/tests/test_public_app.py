"""HTTP-level tests of the public FastAPI app (real routing, validation, CORS, error envelope, rate limit).
Engine = real orchestrator + hashing embedder + in-memory store + fake LLM (SYNTHETIC data)."""
from __future__ import annotations

import re

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from ai.dataset.prepare import prepare  # noqa: E402
from ai.embeddings.base import HashingEmbedder  # noqa: E402
from ai.generation.llm import LLMError, LLMResult  # noqa: E402
from ai.orchestration.cache import AnswerCache  # noqa: E402
from ai.orchestration.config import RAGConfig  # noqa: E402
from ai.orchestration.factory import build_orchestrator  # noqa: E402
from ai.pipeline.indexing.indexer import index_passages  # noqa: E402
from ai.retrieval.store import InMemoryVectorStore  # noqa: E402
from backend.app.core.config import Settings  # noqa: E402
from backend.app.core.metrics import Metrics  # noqa: E402
from backend.app.public_app import create_public_app  # noqa: E402
from backend.app.public_service import PublicAskService  # noqa: E402
from backend.app.security.ratelimit import RateLimiter  # noqa: E402
from tests.unit.fixtures import TEST, TRAIN  # noqa: E402

Q = "الرياض عاصمة المملكة العربية السعودية"
SOURCE_KEYS = {"rank", "passage_id", "title", "text", "score", "cited", "source_url", "source_category"}
META_KEYS = {"cached", "latency_ms", "trace_id", "model", "grounding_score", "pii_masked"}   # what the frontend types need


class FakeLLM:
    def __init__(self):
        self.fail = False

    def generate(self, system, user):
        if self.fail:
            raise LLMError("down")
        if "قمر" in user.split("السؤال:")[-1]:
            return LLMResult("[[INSUFFICIENT_EVIDENCE]]", "m", {"total_tokens": 5}, .01)
        top = re.search(r'<passage id="S1"[^>]*>\n(.*?)\n</passage>', user, re.S).group(1)
        return LLMResult(f"{top} [S1].", "fake-model", {"total_tokens": 10}, .01)


def make(limit=50, env="development", trust_proxy=False, cors=("http://localhost:5173",), empty=False):
    res = prepare({"train": TRAIN, "test": TEST}, "r")
    emb, st, llm = HashingEmbedder(128), InMemoryVectorStore(), FakeLLM()
    if not empty:
        index_passages(res.passages, emb, st)
    else:
        st.ensure_collection(128)
    rag = build_orchestrator(emb, st, llm, res.passages, "hybrid", 3, RAGConfig(grounding_mode="strict"), AnswerCache())
    m = Metrics()
    settings = Settings(environment=env, cors_origins=cors, metrics_token="tok")
    app = create_public_app(PublicAskService(rag, RateLimiter(limit, 60), m), m, settings, rag, ["مثال؟"],
                            {"retrieval_mode": "hybrid", "rag_config": rag.cfg.public_dict()}, trust_proxy)
    return TestClient(app), llm


def test_health_ready_examples():
    c, _ = make()
    assert c.get("/api/v1/health").json() == {"status": "ok"}
    r = c.get("/api/v1/ready")
    assert r.status_code == 200 and r.json()["checks"]["index"] == "ok"
    assert c.get("/api/v1/examples").json() == {"examples": ["مثال؟"]}


def test_ready_is_503_when_index_empty():
    c, _ = make(empty=True)
    r = c.get("/api/v1/ready")
    assert r.status_code == 503 and r.json()["checks"]["index"] == "empty"


def test_ask_contract_matches_frontend_types():
    c, _ = make()
    r = c.post("/api/v1/ask", json={"question": Q})
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "answered" and "[S1]" in d["answer"]
    assert d["sources"] and SOURCE_KEYS <= set(d["sources"][0]) and d["sources"][0]["cited"] is True
    assert META_KEYS <= set(d["meta"])
    assert "X-Request-ID" in r.headers and r.headers["x-content-type-options"] == "nosniff"


def test_out_of_scope_has_no_sources():
    d = make()[0].post("/api/v1/ask", json={"question": "كم عدد أقمار المشتري؟ قمر"}).json()
    assert d["status"] == "out_of_scope" and d["sources"] == []


@pytest.mark.parametrize("body", [{}, {"question": ""}, {"question": "x" * 1001}, {"question": 5}, {"q": "x"}])
def test_invalid_bodies_get_422_envelope(body):
    r = make()[0].post("/api/v1/ask", json=body)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_whitespace_question_is_422():
    r = make()[0].post("/api/v1/ask", json={"question": "   "})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_llm_failure_is_503_without_leaking_details():
    c, llm = make(); llm.fail = True
    r = c.post("/api/v1/ask", json={"question": Q})
    assert r.status_code == 503 and r.json()["error"]["code"] == "upstream_unavailable" and "down" not in r.text


def test_rate_limit_is_per_client_and_trusts_proxy_header_only_when_enabled():
    c, _ = make(limit=2)
    for _ in range(2):
        assert c.post("/api/v1/ask", json={"question": Q}).status_code == 200
    r = c.post("/api/v1/ask", json={"question": Q})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
    # header ignored when proxy is not trusted: spoofing does not reset the limit
    assert c.post("/api/v1/ask", json={"question": Q}, headers={"X-Forwarded-For": "9.9.9.9"}).status_code == 429
    c2, _ = make(limit=1, trust_proxy=True)
    assert c2.post("/api/v1/ask", json={"question": Q}, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert c2.post("/api/v1/ask", json={"question": Q}, headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 200
    assert c2.post("/api/v1/ask", json={"question": Q}, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 429


def test_feedback():
    c, _ = make()
    assert c.post("/api/v1/feedback", json={"rating": "up", "status": "answered"}).status_code == 204
    assert c.post("/api/v1/feedback", json={"rating": "meh", "status": "answered"}).status_code == 422
    assert c.post("/api/v1/feedback", json={"rating": "up", "status": "bogus"}).status_code == 422


def test_metrics_requires_token():
    c, _ = make()
    assert c.get("/metrics").status_code == 403
    assert c.get("/metrics", headers={"Authorization": "Bearer nope"}).status_code == 403
    c.post("/api/v1/ask", json={"question": Q})
    body = c.get("/metrics", headers={"Authorization": "Bearer tok"}).text
    assert "adip_asks_total" in body and Q not in body


def test_cors_only_for_configured_origin():
    c, _ = make()
    ok = c.options("/api/v1/ask", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
                                           "Access-Control-Request-Headers": "content-type"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = c.options("/api/v1/ask", headers={"Origin": "http://evil.test", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in bad.headers


def test_production_refuses_unsafe_config_and_hides_docs():
    with pytest.raises(RuntimeError):
        make(env="production", cors=())
    c, _ = make(env="production", cors=("https://x.test",))
    assert c.get("/docs").status_code == 404

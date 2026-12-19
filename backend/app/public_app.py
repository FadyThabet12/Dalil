"""FastAPI wrapper for the public service. UNTESTED offline (fastapi is not installable in the build sandbox)."""
from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from backend.app.core.config import Settings
from backend.app.core.metrics import Metrics
from backend.app.domain import DomainError
from backend.app.public_service import PublicAskService

log = logging.getLogger("adip")


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class FeedbackIn(BaseModel):
    rating: str = Field(max_length=4)
    status: str = Field(max_length=30)


def client_key(request: Request, trust_proxy: bool) -> str:
    if trust_proxy and request.headers.get("x-forwarded-for"):
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def create_public_app(service: PublicAskService, metrics: Metrics, settings: Settings, rag, examples: list[str],
                      info: dict, trust_proxy: bool = False) -> FastAPI:
    problems = settings.public_production_problems()
    if problems:
        raise RuntimeError("unsafe production config: " + "; ".join(problems))
    app = FastAPI(title="Dalil", version="0.2.0", docs_url=None if settings.environment == "production" else "/docs")
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])

    @app.middleware("http")
    async def observe(request: Request, call_next):
        rid, t0 = uuid.uuid4().hex[:12], time.monotonic()
        try:
            resp = await call_next(request)
        except Exception:
            log.exception("unhandled error rid=%s path=%s", rid, request.url.path)
            resp = JSONResponse({"error": {"code": "internal_error", "message": "Internal server error"}}, 500)
        path = getattr(request.scope.get("route"), "path", "unmatched")
        metrics.inc("adip_http_requests_total", method=request.method, path=path, status=str(resp.status_code))
        metrics.observe("adip_http_request_seconds", time.monotonic() - t0, path=path)
        resp.headers["X-Request-ID"] = rid
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    @app.exception_handler(DomainError)
    async def domain_error(_, exc: DomainError):
        return JSONResponse({"error": {"code": exc.code, "message": str(exc)}}, exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_, exc: RequestValidationError):
        return JSONResponse({"error": {"code": "validation_error", "message": "Invalid request"}}, 422)

    @app.post("/api/v1/ask")
    def ask(body: AskIn, request: Request):
        return service.ask(body.question, client_key(request, trust_proxy))

    @app.get("/api/v1/examples")
    def get_examples():
        return {"examples": examples}

    @app.post("/api/v1/feedback", status_code=204)
    def feedback(body: FeedbackIn):
        service.feedback(body.rating, body.status)

    @app.get("/api/v1/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/v1/ready")
    def ready():
        store = getattr(rag, "vector_store", None)
        checks = {"retrieval_mode": info.get("retrieval_mode"), "scope_gate": "calibrated" if info.get("rag_config", {}).get("scope_gate_calibrated") else "uncalibrated"}
        try:
            checks["index"] = "ok" if store is not None and store.count() > 0 else "empty"
        except Exception:
            checks["index"] = "down"
        ok = checks["index"] == "ok"
        return JSONResponse({"status": "ready" if ok else "not_ready", "checks": checks}, 200 if ok else 503)

    @app.get("/metrics", include_in_schema=False)
    def prom(request: Request):
        tok = settings.metrics_token
        if not tok or request.headers.get("authorization") != f"Bearer {tok}":
            return PlainTextResponse("forbidden", 403)
        return PlainTextResponse(metrics.render())

    return app

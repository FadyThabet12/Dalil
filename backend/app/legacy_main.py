"""LEGACY accounts mode (login + conversations + PostgreSQL). NOT used by the default app; kept for reference. UNTESTED offline."""
from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.exceptions import RequestValidationError

from backend.app.core.container import Container, build_container
from backend.app.domain import DomainError

log = logging.getLogger("adip")


def create_app(container: Container | None = None) -> FastAPI:
    c = container or build_container()
    app = FastAPI(title="ADIP API", version="0.1.0", docs_url=None if c.settings.environment == "production" else "/docs")
    app.state.container = c
    app.add_middleware(CORSMiddleware, allow_origins=list(c.settings.cors_origins),
                       allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def observe(request: Request, call_next):
        rid, t0 = uuid.uuid4().hex[:12], time.monotonic()
        try:
            resp = await call_next(request)
        except Exception:
            log.exception("unhandled error rid=%s path=%s", rid, request.url.path)   # no bodies, no headers
            resp = JSONResponse({"error": {"code": "internal_error", "message": "Internal server error"}}, 500)
        route = request.scope.get("route")
        path = getattr(route, "path", "unmatched")            # template, not raw URL: low cardinality, no PII
        c.metrics.inc("adip_http_requests_total", method=request.method, path=path, status=str(resp.status_code))
        c.metrics.observe("adip_http_request_seconds", time.monotonic() - t0, path=path)
        resp.headers["X-Request-ID"] = rid
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    @app.exception_handler(DomainError)
    async def domain_error(_, exc: DomainError):
        return JSONResponse({"error": {"code": exc.code, "message": str(exc)}}, exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_, exc: RequestValidationError):
        return JSONResponse({"error": {"code": "validation_error", "message": "Invalid request"}}, 422)

    @app.get("/metrics", include_in_schema=False)
    def metrics(request: Request):
        tok = c.settings.metrics_token
        if not tok or request.headers.get("authorization") != f"Bearer {tok}":
            return PlainTextResponse("forbidden", 403)
        return PlainTextResponse(c.metrics.render())

    from backend.app.api.v1.routes import router
    app.include_router(router)
    return app


def app_factory() -> FastAPI:   # uvicorn --factory backend.app.main:app_factory
    return create_app()

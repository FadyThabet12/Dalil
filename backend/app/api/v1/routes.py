from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from backend.app.api import deps
from backend.app.domain import User
from backend.app.schemas import api as sc

router = APIRouter(prefix="/api/v1")


def _msg(m) -> sc.MessageOut:
    return sc.MessageOut(id=m.id, role=m.role, content=m.content, insufficient_evidence=m.insufficient_evidence,
                         sources=[sc.SourceOut(passage_id=s.passage_id, rank=s.rank, score=s.score, cited=s.cited,
                                               text=s.text, title=s.title, metadata=s.metadata) for s in m.sources],
                         created_at=m.created_at)


# ---- auth ----
@router.post("/auth/register", response_model=sc.UserOut, status_code=201)
def register(body: sc.RegisterIn, request: Request, svc=Depends(deps.auth_service)):
    deps.container(request).auth_limiter.check(deps.client_key(request))
    return svc.register(body.email, body.full_name, body.password)


@router.post("/auth/login", response_model=sc.TokenOut)
def login(body: sc.LoginIn, request: Request, svc=Depends(deps.auth_service)):
    deps.container(request).auth_limiter.check(deps.client_key(request))
    return sc.TokenOut(access_token=svc.login(body.email, body.password))


@router.get("/auth/me", response_model=sc.UserOut)
def me(user: User = Depends(deps.current_user)):
    return user


# ---- chat ----
@router.post("/chat/ask", response_model=sc.AskOut)
def ask(body: sc.AskIn, request: Request, user: User = Depends(deps.current_user), svc=Depends(deps.chat_service)):
    c = deps.container(request)
    c.ask_limiter.check(str(user.id))
    conv, um, am = svc.ask(user, body.question, body.conversation_id)
    t = am.meta.get("timings") or {}
    for k in ("retrieval_s", "generation_s", "total_s"):
        if k in t: c.metrics.observe(f"adip_{k}", t[k])
    for k, v in (am.meta.get("token_usage") or {}).items():
        c.metrics.inc("adip_llm_tokens_total", v, kind=k)
    if am.insufficient_evidence: c.metrics.inc("adip_insufficient_evidence_total")
    return sc.AskOut(conversation_id=conv.id, title=conv.title, user_message=_msg(um), assistant_message=_msg(am))


@router.get("/chat/conversations", response_model=list[sc.ConversationOut])
def conversations(user: User = Depends(deps.current_user), svc=Depends(deps.chat_service)):
    return svc.list(user)


@router.get("/chat/conversations/{conversation_id}", response_model=sc.ConversationDetailOut)
def conversation(conversation_id: int, user: User = Depends(deps.current_user), svc=Depends(deps.chat_service)):
    c, msgs = svc.get(user, conversation_id)
    return sc.ConversationDetailOut(id=c.id, title=c.title, created_at=c.created_at, updated_at=c.updated_at,
                                    messages=[_msg(m) for m in msgs])


@router.delete("/chat/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: int, user: User = Depends(deps.current_user), svc=Depends(deps.chat_service)):
    svc.delete(user, conversation_id)
    return Response(status_code=204)


# ---- sources / feedback ----
@router.get("/sources/{passage_id}", response_model=sc.SourcePassageOut)
def source(passage_id: str, _: User = Depends(deps.current_user), svc=Depends(deps.source_service)):
    return svc.get(passage_id)


@router.post("/feedback", status_code=201)
def feedback(body: sc.FeedbackIn, user: User = Depends(deps.current_user), svc=Depends(deps.feedback_service)):
    f = svc.submit(user, body.message_id, body.rating, body.comment)
    return {"id": f.id, "message_id": f.message_id, "rating": f.rating}


# ---- admin ----
@router.get("/admin/metrics")
def admin_metrics(svc=Depends(deps.admin_service)): return svc.metrics()


@router.get("/admin/rag-status")
def admin_rag_status(svc=Depends(deps.admin_service)): return svc.rag_status()


@router.get("/admin/evaluation")
def admin_evaluation(svc=Depends(deps.admin_service)): return svc.evaluation()


# ---- health ----
@router.get("/health")
def health(): return {"status": "ok"}


@router.get("/ready")
def ready(request: Request, response: Response):
    c = deps.container(request)
    checks: dict[str, str] = {}
    try:
        from sqlalchemy import text
        with c.engine.connect() as conn: conn.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception: checks["postgres"] = "down"
    try:
        n = c.store.count()
        checks["corpus_index"] = "ok" if n > 0 else "empty"
    except Exception: checks["corpus_index"] = "down"
    checks["llm"] = "configured" if c.rag is not None else "not_configured"
    ok = checks["postgres"] == "ok" and checks["corpus_index"] == "ok" and checks["llm"] == "configured"
    if not ok: response.status_code = 503
    return {"status": "ready" if ok else "not_ready", "checks": checks}

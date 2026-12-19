from __future__ import annotations

from fastapi import Depends, Header, Request

from backend.app.domain import Unauthorized, UpstreamUnavailable, User
from backend.app.repositories.sql import SqlRepo
from backend.app.services.auth import AuthService
from backend.app.services.chat import ChatService
from backend.app.services.misc import AdminService, FeedbackService, SourceService


def container(request: Request):
    return request.app.state.container


def get_repo(request: Request):
    c = container(request)
    session = c.session_factory()
    try:
        yield SqlRepo(session)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def auth_service(request: Request, repo=Depends(get_repo)) -> AuthService:
    s = container(request).settings
    return AuthService(repo, s.jwt_secret, s.jwt_expire_minutes, s.admin_emails)


def current_user(authorization: str | None = Header(default=None), svc: AuthService = Depends(auth_service)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized("missing bearer token")
    return svc.authenticate(authorization[7:].strip())


def chat_service(request: Request, repo=Depends(get_repo)) -> ChatService:
    c = container(request)
    if c.rag is None:
        raise UpstreamUnavailable("LLM is not configured on this server")
    return ChatService(repo, c.rag)


def feedback_service(repo=Depends(get_repo)) -> FeedbackService: return FeedbackService(repo)
def source_service(request: Request) -> SourceService: return SourceService(container(request).store)


def admin_service(request: Request, user: User = Depends(current_user), repo=Depends(get_repo)) -> AdminService:
    AdminService.require_admin(user)
    c = container(request)
    return AdminService(repo, c.settings, c.llm_cfg.public_dict(), c.store, c.metrics.snapshot)


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"

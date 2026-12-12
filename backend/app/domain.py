"""Framework-free domain objects and errors for the backend."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DomainError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str = ""):
        super().__init__(message or self.code)


class ValidationFailed(DomainError): status, code = 422, "validation_error"
class Unauthorized(DomainError): status, code = 401, "unauthorized"
class Forbidden(DomainError): status, code = 403, "forbidden"
class NotFound(DomainError): status, code = 404, "not_found"
class Conflict(DomainError): status, code = 409, "conflict"
class RateLimited(DomainError): status, code = 429, "rate_limited"
class UpstreamUnavailable(DomainError): status, code = 503, "upstream_unavailable"


@dataclass
class User:
    id: int
    email: str
    full_name: str
    password_hash: str = field(repr=False)
    role: str = "user"
    created_at: datetime = field(default_factory=utcnow)


@dataclass
class SourceRef:
    passage_id: str
    rank: int
    score: float
    cited: bool
    text: str
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Message:
    id: int
    conversation_id: int
    role: str                      # "user" | "assistant"
    content: str
    insufficient_evidence: bool = False
    sources: list[SourceRef] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)


@dataclass
class Conversation:
    id: int
    user_id: int
    title: str
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)


@dataclass
class Feedback:
    id: int
    message_id: int
    user_id: int
    rating: int                    # +1 / -1
    comment: str | None
    created_at: datetime = field(default_factory=utcnow)

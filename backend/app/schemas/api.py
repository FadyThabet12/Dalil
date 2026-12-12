from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RegisterIn(BaseModel):
    email: str = Field(max_length=254)
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; email: str; full_name: str; role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    conversation_id: int | None = None


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    passage_id: str; rank: int; score: float; cited: bool; text: str
    title: str | None = None; metadata: dict[str, Any] = {}


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; role: str; content: str; insufficient_evidence: bool
    sources: list[SourceOut] = []; created_at: datetime


class AskOut(BaseModel):
    conversation_id: int; title: str; user_message: MessageOut; assistant_message: MessageOut


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; title: str; created_at: datetime; updated_at: datetime


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut]


class FeedbackIn(BaseModel):
    message_id: int
    rating: int = Field(description="1 or -1")
    comment: str | None = Field(default=None, max_length=1000)


class SourcePassageOut(BaseModel):
    passage_id: str; title: str | None = None; text: str
    source_url: str | None = None; source_category: str | None = None; dataset_revision: str | None = None

from __future__ import annotations

from typing import Protocol

from ai.generation.llm import LLMError
from ai.orchestration.rag import RAGResult
from backend.app.domain import Conversation, Message, NotFound, SourceRef, UpstreamUnavailable, User
from backend.app.repositories.base import Repo


class Answerer(Protocol):
    def answer(self, question: str) -> RAGResult: ...


class ChatService:
    def __init__(self, repo: Repo, rag: Answerer):
        self.repo, self.rag = repo, rag

    def _own(self, user: User, conversation_id: int) -> Conversation:
        c = self.repo.get_conversation(conversation_id)
        if c is None: raise NotFound("conversation not found")
        if c.user_id != user.id: raise NotFound("conversation not found")   # don't leak existence
        return c

    def ask(self, user: User, question: str, conversation_id: int | None = None) -> tuple[Conversation, Message, Message]:
        q = question.strip()
        conv = self._own(user, conversation_id) if conversation_id else None
        try:
            result = self.rag.answer(q)          # raises ValueError on empty/oversize question
        except LLMError:
            raise UpstreamUnavailable("answer generation is temporarily unavailable") from None
        except ValueError as e:
            from backend.app.domain import ValidationFailed
            raise ValidationFailed(str(e)) from None
        conv = conv or self.repo.create_conversation(user.id, q[:60])
        user_msg = self.repo.add_message(conv.id, "user", q, False, [], {})
        cited = {p.passage_id for p in result.cited_sources}
        sources = [SourceRef(p.passage_id, p.rank, p.score, p.passage_id in cited, p.text, p.title,
                             dict(p.metadata)) for p in result.sources]
        r = result.response
        meta = {"prompt_version": r.generation_metadata.get("prompt_version"),
                "model": r.generation_metadata.get("model"), "token_usage": r.token_usage,
                "timings": result.timings, "insufficient_reason": result.flags.get("insufficient_reason"),
                "injection_flagged_ids": result.flags.get("injection_flagged_ids", [])}
        a_msg = self.repo.add_message(conv.id, "assistant", r.answer, r.insufficient_evidence, sources, meta)
        self.repo.touch_conversation(conv.id)
        return conv, user_msg, a_msg

    def list(self, user: User) -> list[Conversation]:
        return self.repo.list_conversations(user.id)

    def get(self, user: User, conversation_id: int) -> tuple[Conversation, list[Message]]:
        c = self._own(user, conversation_id)
        return c, self.repo.list_messages(c.id)

    def delete(self, user: User, conversation_id: int) -> None:
        self.repo.delete_conversation(self._own(user, conversation_id).id)

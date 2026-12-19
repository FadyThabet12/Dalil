"""Repository contract + in-memory implementation (used by unit tests)."""
from __future__ import annotations

from typing import Protocol

from backend.app.domain import Conversation, Feedback, Message, SourceRef, User, utcnow


class Repo(Protocol):
    def add_user(self, email: str, full_name: str, password_hash: str, role: str) -> User: ...
    def get_user(self, user_id: int) -> User | None: ...
    def get_user_by_email(self, email: str) -> User | None: ...
    def create_conversation(self, user_id: int, title: str) -> Conversation: ...
    def get_conversation(self, conversation_id: int) -> Conversation | None: ...
    def list_conversations(self, user_id: int) -> list[Conversation]: ...
    def delete_conversation(self, conversation_id: int) -> None: ...
    def touch_conversation(self, conversation_id: int) -> None: ...
    def add_message(self, conversation_id: int, role: str, content: str, insufficient: bool,
                    sources: list[SourceRef], meta: dict) -> Message: ...
    def get_message(self, message_id: int) -> Message | None: ...
    def list_messages(self, conversation_id: int) -> list[Message]: ...
    def upsert_feedback(self, message_id: int, user_id: int, rating: int, comment: str | None) -> Feedback: ...
    def feedback_summary(self) -> dict: ...
    def counts(self) -> dict: ...


class InMemoryRepo:
    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self.convs: dict[int, Conversation] = {}
        self.msgs: dict[int, Message] = {}
        self.fb: dict[tuple[int, int], Feedback] = {}
        self._n = 0

    def _id(self) -> int:
        self._n += 1
        return self._n

    def add_user(self, email, full_name, password_hash, role):
        u = User(self._id(), email, full_name, password_hash, role); self.users[u.id] = u; return u

    def get_user(self, user_id): return self.users.get(user_id)

    def get_user_by_email(self, email):
        return next((u for u in self.users.values() if u.email == email), None)

    def create_conversation(self, user_id, title):
        c = Conversation(self._id(), user_id, title); self.convs[c.id] = c; return c

    def get_conversation(self, conversation_id): return self.convs.get(conversation_id)

    def list_conversations(self, user_id):
        return sorted((c for c in self.convs.values() if c.user_id == user_id),
                      key=lambda c: c.updated_at, reverse=True)

    def delete_conversation(self, conversation_id):
        self.convs.pop(conversation_id, None)
        for mid in [m.id for m in self.msgs.values() if m.conversation_id == conversation_id]:
            del self.msgs[mid]
            for k in [k for k in self.fb if k[0] == mid]:
                del self.fb[k]

    def touch_conversation(self, conversation_id):
        self.convs[conversation_id].updated_at = utcnow()

    def add_message(self, conversation_id, role, content, insufficient, sources, meta):
        m = Message(self._id(), conversation_id, role, content, insufficient, list(sources), dict(meta))
        self.msgs[m.id] = m; return m

    def get_message(self, message_id): return self.msgs.get(message_id)

    def list_messages(self, conversation_id):
        return sorted((m for m in self.msgs.values() if m.conversation_id == conversation_id), key=lambda m: m.id)

    def upsert_feedback(self, message_id, user_id, rating, comment):
        f = Feedback(self.fb.get((message_id, user_id), Feedback(self._id(), 0, 0, 0, None)).id,
                     message_id, user_id, rating, comment)
        self.fb[(message_id, user_id)] = f; return f

    def feedback_summary(self):
        ups = sum(1 for f in self.fb.values() if f.rating > 0)
        return {"total": len(self.fb), "positive": ups, "negative": len(self.fb) - ups}

    def counts(self):
        return {"users": len(self.users), "conversations": len(self.convs),
                "messages": len(self.msgs)}

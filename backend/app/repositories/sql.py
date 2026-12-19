"""SQLAlchemy implementation of Repo. UNTESTED offline: run against PostgreSQL in CI integration tests."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.domain import Conversation, Feedback, Message, SourceRef, User, utcnow
from backend.app.models import orm as o


def _user(r: o.UserORM) -> User: return User(r.id, r.email, r.full_name, r.password_hash, r.role, r.created_at)
def _conv(r: o.ConversationORM) -> Conversation: return Conversation(r.id, r.user_id, r.title, r.created_at, r.updated_at)
def _src(r: o.RetrievedSourceORM) -> SourceRef:
    return SourceRef(r.passage_id, r.rank, r.score, r.cited, r.text, r.title, dict(r.meta or {}))
def _msg(r: o.MessageORM) -> Message:
    return Message(r.id, r.conversation_id, r.role, r.content, r.insufficient_evidence,
                   [_src(s) for s in r.sources], dict(r.meta or {}), r.created_at)


class SqlRepo:
    def __init__(self, session: Session): self.s = session

    def add_user(self, email, full_name, password_hash, role):
        r = o.UserORM(email=email, full_name=full_name, password_hash=password_hash, role=role)
        self.s.add(r); self.s.flush(); return _user(r)

    def get_user(self, user_id):
        r = self.s.get(o.UserORM, user_id); return _user(r) if r else None

    def get_user_by_email(self, email):
        r = self.s.scalar(select(o.UserORM).where(o.UserORM.email == email)); return _user(r) if r else None

    def create_conversation(self, user_id, title):
        r = o.ConversationORM(user_id=user_id, title=title); self.s.add(r); self.s.flush(); return _conv(r)

    def get_conversation(self, conversation_id):
        r = self.s.get(o.ConversationORM, conversation_id); return _conv(r) if r else None

    def list_conversations(self, user_id):
        q = select(o.ConversationORM).where(o.ConversationORM.user_id == user_id).order_by(o.ConversationORM.updated_at.desc())
        return [_conv(r) for r in self.s.scalars(q)]

    def delete_conversation(self, conversation_id):
        r = self.s.get(o.ConversationORM, conversation_id)
        if r: self.s.delete(r); self.s.flush()

    def touch_conversation(self, conversation_id):
        r = self.s.get(o.ConversationORM, conversation_id); r.updated_at = utcnow(); self.s.flush()

    def add_message(self, conversation_id, role, content, insufficient, sources, meta):
        r = o.MessageORM(conversation_id=conversation_id, role=role, content=content,
                         insufficient_evidence=insufficient, meta=meta,
                         sources=[o.RetrievedSourceORM(passage_id=s.passage_id, rank=s.rank, score=s.score,
                                                       cited=s.cited, text=s.text, title=s.title, meta=s.metadata)
                                  for s in sources])
        self.s.add(r); self.s.flush(); return _msg(r)

    def get_message(self, message_id):
        r = self.s.get(o.MessageORM, message_id); return _msg(r) if r else None

    def list_messages(self, conversation_id):
        q = select(o.MessageORM).where(o.MessageORM.conversation_id == conversation_id).order_by(o.MessageORM.id)
        return [_msg(r) for r in self.s.scalars(q)]

    def upsert_feedback(self, message_id, user_id, rating, comment):
        r = self.s.scalar(select(o.FeedbackORM).where(o.FeedbackORM.message_id == message_id,
                                                      o.FeedbackORM.user_id == user_id))
        if r: r.rating, r.comment = rating, comment
        else:
            r = o.FeedbackORM(message_id=message_id, user_id=user_id, rating=rating, comment=comment); self.s.add(r)
        self.s.flush(); return Feedback(r.id, r.message_id, r.user_id, r.rating, r.comment, r.created_at)

    def feedback_summary(self):
        total = self.s.scalar(select(func.count(o.FeedbackORM.id))) or 0
        pos = self.s.scalar(select(func.count(o.FeedbackORM.id)).where(o.FeedbackORM.rating > 0)) or 0
        return {"total": total, "positive": pos, "negative": total - pos}

    def counts(self):
        c = lambda m: self.s.scalar(select(func.count(m.id))) or 0
        return {"users": c(o.UserORM), "conversations": c(o.ConversationORM), "messages": c(o.MessageORM)}

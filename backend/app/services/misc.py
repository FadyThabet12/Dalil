"""Feedback, source lookup and admin status services."""
from __future__ import annotations

import json
from pathlib import Path

from ai.retrieval.store import VectorStore
from backend.app.core.config import Settings
from backend.app.domain import Feedback, Forbidden, NotFound, User, ValidationFailed
from backend.app.repositories.base import Repo


class FeedbackService:
    def __init__(self, repo: Repo): self.repo = repo

    def submit(self, user: User, message_id: int, rating: int, comment: str | None) -> Feedback:
        if rating not in (-1, 1): raise ValidationFailed("rating must be -1 or 1")
        if comment is not None and len(comment) > 1000: raise ValidationFailed("comment too long")
        m = self.repo.get_message(message_id)
        c = self.repo.get_conversation(m.conversation_id) if m else None
        if not m or not c or c.user_id != user.id or m.role != "assistant":
            raise NotFound("message not found")
        return self.repo.upsert_feedback(message_id, user.id, rating, comment)


class SourceService:
    def __init__(self, store: VectorStore): self.store = store

    def get(self, passage_id: str) -> dict:
        p = self.store.get(passage_id)
        if p is None: raise NotFound("passage not found")
        # Only fields that exist in the dataset; never invent page numbers.
        return {k: p.get(k) for k in ("passage_id", "title", "text", "source_url", "source_category",
                                      "dataset_revision")}


class AdminService:
    def __init__(self, repo: Repo, settings: Settings, llm_public: dict, store: VectorStore | None, metrics_snapshot):
        self.repo, self.s, self.llm, self.store, self.snap = repo, settings, llm_public, store, metrics_snapshot

    @staticmethod
    def require_admin(user: User) -> None:
        if user.role != "admin": raise Forbidden("admin only")

    def _read_json(self, path: Path):
        try: return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError): return None

    def rag_status(self) -> dict:
        manifest = self._read_json(Path(self.s.manifest_path))
        index = {"manifest_found": manifest is not None, "manifest": manifest, "problems": []}
        if self.store is not None:
            try:
                index["live_count"], index["live_dim"] = self.store.count(), self.store.dim()
                if manifest:
                    if index["live_count"] != manifest["passage_count"]: index["problems"].append("count mismatch")
                    if index["live_dim"] != manifest["embedding_dim"]: index["problems"].append("dim mismatch")
            except Exception:
                index["problems"].append("vector store unreachable")
        else:
            index["problems"].append("vector store not configured")
        return {"index": index, "embedding_model": self.s.embedding_model, "llm": self.llm, "top_k": self.s.top_k}

    def evaluation(self) -> dict:
        d = Path(self.s.reports_dir)
        reports = {f.stem: self._read_json(f) for f in sorted(d.glob("*.json"))} if d.is_dir() else {}
        return {"reports": reports, "note": None if reports else "No evaluation reports have been generated yet."}

    def metrics(self) -> dict:
        return {"counts": self.repo.counts(), "feedback": self.repo.feedback_summary(), **self.snap()}

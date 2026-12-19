import json, tempfile, unittest
from pathlib import Path
from ai.dataset.prepare import prepare
from ai.embeddings.base import HashingEmbedder
from ai.generation.llm import LLMError, LLMResult
from ai.orchestration.rag import RAGOrchestrator
from ai.pipeline.indexing.indexer import index_passages
from ai.retrieval.retriever import Retriever
from ai.retrieval.store import InMemoryVectorStore
from backend.app.core.config import Settings
from backend.app.core.metrics import Metrics
from backend.app.domain import (Conflict, Forbidden, NotFound, RateLimited, Unauthorized,
                                UpstreamUnavailable, ValidationFailed)
from backend.app.repositories.base import InMemoryRepo
from backend.app.security.passwords import hash_password, verify_password
from backend.app.security.ratelimit import RateLimiter
from backend.app.security.tokens import create_token, decode_token
from backend.app.services.auth import AuthService
from backend.app.services.chat import ChatService
from backend.app.services.misc import AdminService, FeedbackService, SourceService
from tests.unit.fixtures import TEST, TRAIN

SECRET = "x" * 40


class TestSecurity(unittest.TestCase):
    def test_password_hash(self):
        h = hash_password("correct horse")
        self.assertTrue(verify_password("correct horse", h))
        self.assertFalse(verify_password("wrong", h))
        self.assertNotEqual(h, hash_password("correct horse"))      # salted
        self.assertFalse(verify_password("x", "garbage"))

    def test_token_roundtrip_expiry_tamper_and_weak_secret(self):
        t = create_token(7, SECRET, 60)
        self.assertEqual(decode_token(t, SECRET), 7)
        with self.assertRaises(Unauthorized): decode_token(t, "y" * 40)
        with self.assertRaises(Unauthorized): decode_token(create_token(7, SECRET, 1, now=1000), SECRET)
        with self.assertRaises(Unauthorized): decode_token("not.a.jwt", SECRET)
        with self.assertRaises(ValueError): create_token(1, "short", 5)

    def test_alg_none_rejected(self):
        import jwt
        forged = jwt.encode({"sub": "1", "exp": 9999999999}, key="", algorithm="none")
        with self.assertRaises(Unauthorized): decode_token(forged, SECRET)

    def test_rate_limiter(self):
        now = [0.0]; rl = RateLimiter(2, 10, clock=lambda: now[0])
        rl.check("a"); rl.check("a")
        with self.assertRaises(RateLimited): rl.check("a")
        rl.check("b"); now[0] = 11; rl.check("a")


class TestAuth(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRepo()
        self.auth = AuthService(self.repo, SECRET, admin_emails=("boss@x.com",))

    def test_register_login_authenticate(self):
        u = self.auth.register(" A@X.com ", "Ali", "password123")
        self.assertEqual(u.email, "a@x.com"); self.assertEqual(u.role, "user")
        self.assertEqual(self.auth.authenticate(self.auth.login("a@x.com", "password123")).id, u.id)

    def test_validation_and_conflict(self):
        for bad in [("bad", "n", "password123"), ("a@x.com", "", "password123"), ("a@x.com", "n", "short")]:
            with self.assertRaises(ValidationFailed): self.auth.register(*bad)
        self.auth.register("a@x.com", "n", "password123")
        with self.assertRaises(Conflict): self.auth.register("A@x.com", "n", "password123")

    def test_login_failures_same_message(self):
        self.auth.register("a@x.com", "n", "password123")
        msgs = set()
        for e, p in [("a@x.com", "wrong-pass"), ("nobody@x.com", "password123")]:
            with self.assertRaises(Unauthorized) as cm: self.auth.login(e, p)
            msgs.add(str(cm.exception))
        self.assertEqual(len(msgs), 1)

    def test_admin_role_from_config_and_deleted_user_token(self):
        self.assertEqual(self.auth.register("boss@x.com", "B", "password123").role, "admin")
        u = self.auth.register("c@x.com", "C", "password123"); tok = self.auth.login("c@x.com", "password123")
        del self.repo.users[u.id]
        with self.assertRaises(Unauthorized): self.auth.authenticate(tok)

    def test_password_hash_never_in_repr(self):
        self.assertNotIn("scrypt", repr(self.auth.register("a@x.com", "n", "password123")))


class ScriptedLLM:
    def __init__(self): self.mode = "cite"
    def generate(self, system, user):
        if self.mode == "boom": raise LLMError("x")
        if self.mode == "decline": return LLMResult("[[INSUFFICIENT_EVIDENCE]]", "m", None, .01)
        return LLMResult("جواب [S1] [S88]", "m", {"total_tokens": 9}, .01)


class Base(unittest.TestCase):
    def setUp(self):
        res = prepare({"train": TRAIN, "test": TEST}, "rev1")
        emb, self.store = HashingEmbedder(128), InMemoryVectorStore()
        index_passages(res.passages, emb, self.store)
        self.llm = ScriptedLLM()
        self.repo = InMemoryRepo()
        self.auth = AuthService(self.repo, SECRET)
        self.chat = ChatService(self.repo, RAGOrchestrator(Retriever(emb, self.store, top_k=3), self.llm))
        self.u1 = self.auth.register("a@x.com", "A", "password123")
        self.u2 = self.auth.register("b@x.com", "B", "password123")


class TestChat(Base):
    def test_ask_persists_conversation_and_sources(self):
        conv, um, am = self.chat.ask(self.u1, "الرياض عاصمة المملكة العربية السعودية")
        self.assertEqual(am.role, "assistant"); self.assertEqual(len(am.sources), 3)
        cited = [s for s in am.sources if s.cited]
        self.assertEqual(len(cited), 1)                        # S88 invented -> dropped, S1 kept
        self.assertNotIn("S88", am.content)
        self.assertEqual(am.meta["model"], "m"); self.assertEqual(am.meta["token_usage"], {"total_tokens": 9})
        c2, msgs = self.chat.get(self.u1, conv.id)
        self.assertEqual([m.role for m in msgs], ["user", "assistant"])
        _, _, am2 = self.chat.ask(self.u1, "سؤال آخر", conv.id)
        self.assertEqual(len(self.chat.get(self.u1, conv.id)[1]), 4)

    def test_insufficient_evidence_persisted_flag(self):
        self.llm.mode = "decline"
        _, _, am = self.chat.ask(self.u1, "سؤال")
        self.assertTrue(am.insufficient_evidence); self.assertEqual(am.meta["insufficient_reason"], "model_declined")

    def test_llm_failure_maps_to_503_and_nothing_persisted(self):
        self.llm.mode = "boom"
        with self.assertRaises(UpstreamUnavailable): self.chat.ask(self.u1, "سؤال")
        self.assertEqual(self.repo.counts()["conversations"], 0)

    def test_empty_and_oversize_rejected(self):
        with self.assertRaises(ValidationFailed): self.chat.ask(self.u1, "   ")
        with self.assertRaises(ValidationFailed): self.chat.ask(self.u1, "ا" * 2000)

    def test_ownership_isolation(self):
        conv, *_ = self.chat.ask(self.u1, "سؤال")
        for fn in (lambda: self.chat.get(self.u2, conv.id), lambda: self.chat.delete(self.u2, conv.id),
                   lambda: self.chat.ask(self.u2, "x", conv.id)):
            with self.assertRaises(NotFound): fn()
        self.assertEqual(self.chat.list(self.u2), [])
        self.chat.delete(self.u1, conv.id)
        with self.assertRaises(NotFound): self.chat.get(self.u1, conv.id)
        self.assertEqual(self.repo.counts()["messages"], 0)


class TestFeedbackSourcesAdmin(Base):
    def test_feedback_rules(self):
        conv, um, am = self.chat.ask(self.u1, "سؤال")
        fb = FeedbackService(self.repo)
        fb.submit(self.u1, am.id, 1, None); fb.submit(self.u1, am.id, -1, "x")   # upsert
        self.assertEqual(self.repo.feedback_summary(), {"total": 1, "positive": 0, "negative": 1})
        with self.assertRaises(NotFound): fb.submit(self.u2, am.id, 1, None)       # not owner
        with self.assertRaises(NotFound): fb.submit(self.u1, um.id, 1, None)       # user message
        with self.assertRaises(ValidationFailed): fb.submit(self.u1, am.id, 5, None)

    def test_sources_only_real_fields(self):
        s = SourceService(self.store).get("p_b")
        self.assertIn("الرياض", s["text"]); self.assertNotIn("page", s)
        with self.assertRaises(NotFound): SourceService(self.store).get("p_fake")

    def test_admin_status_reads_real_files_and_detects_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "index_manifest.json").write_text(json.dumps({"passage_count": 99, "embedding_dim": 128}))
            Path(d, "retrieval.json").write_text(json.dumps({"recall@5": 0.5}))
            s = Settings(manifest_path=f"{d}/index_manifest.json", reports_dir=d)
            a = AdminService(self.repo, s, {"model": "m"}, self.store, Metrics().snapshot)
            st = a.rag_status()
            self.assertEqual(st["index"]["problems"], ["count mismatch"])
            self.assertEqual(st["llm"], {"model": "m"})
            self.assertEqual(a.evaluation()["reports"]["retrieval"], {"recall@5": 0.5})
            with self.assertRaises(Forbidden): AdminService.require_admin(self.u1)

    def test_admin_without_files_reports_absence_not_fake_data(self):
        a = AdminService(self.repo, Settings(manifest_path="/nonexistent", reports_dir="/nonexistent"),
                         {}, None, Metrics().snapshot)
        self.assertFalse(a.rag_status()["index"]["manifest_found"])
        self.assertEqual(a.evaluation()["reports"], {})
        self.assertIn("No evaluation", a.evaluation()["note"])


class TestMisc(unittest.TestCase):
    def test_metrics_render(self):
        m = Metrics(); m.inc("req_total", path="/x", status="200"); m.observe("lat", 0.5, path="/x")
        out = m.render()
        self.assertIn('req_total{path="/x",status="200"} 1.0', out); self.assertIn("lat_count", out)

    def test_production_config_guard(self):
        self.assertTrue(Settings(environment="production").production_problems())
        ok = Settings(environment="production", jwt_secret="s" * 40, cors_origins=("https://a.com",),
                      database_url="postgresql://x", metrics_token="t")
        self.assertEqual(ok.production_problems(), [])
        self.assertNotIn("s" * 40, repr(ok))


if __name__ == "__main__":
    unittest.main()


class TestSourceAlignment(Base):
    def test_source_rank_equals_prompt_alias_number(self):
        """The UI maps [S<n>] to the source with rank n; verify the backend guarantees it."""
        seen = {}
        orig = self.llm.generate
        def spy(system, user):
            import re
            seen["aliases"] = re.findall(r'<passage id="S(\d+)"', user)
            seen["texts"] = re.findall(r'<passage id="S\d+"[^>]*>\n(.*?)\n</passage>', user, re.S)
            return orig(system, user)
        self.llm.generate = spy
        _, _, am = self.chat.ask(self.u1, "الرياض عاصمة المملكة العربية السعودية")
        self.assertEqual([str(s.rank) for s in am.sources], seen["aliases"])
        self.assertEqual([s.text for s in am.sources], seen["texts"])

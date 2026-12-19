"""Fixed-corpus scope guards: fail if upload/fine-tuning features appear in code."""
import re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = [p for ext in ("py", "ts", "tsx", "html") for d in ("ai", "backend", "frontend/src", "frontend/index.html", "scripts")
        for p in ([ROOT / d] if (ROOT / d).is_file() else (ROOT / d).rglob(f"*.{ext}"))]
FORBIDDEN = [r"UploadFile", r"type=[\"']file[\"']", r"multipart", r"FormData", r"dragover|onDrop\b|ondrop",
             r"\.upload\(", r"createdocument|document_upload|user_documents", r"Trainer\(|\.fine_?tune|peft|lora_config"]


class TestScope(unittest.TestCase):
    def test_no_upload_or_finetune_code(self):
        hits = []
        for p in CODE:
            if p.name == "test_scope_guards.py": continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            for pat in FORBIDDEN:
                if re.search(pat, txt, re.I): hits.append(f"{p.relative_to(ROOT)}: {pat}")
        self.assertEqual(hits, [])

    def test_no_secrets_committed(self):
        for p in CODE + [ROOT / ".env.example"]:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(re.search(r"sk-[A-Za-z0-9]{20,}", txt), p)
        self.assertRegex((ROOT / ".env.example").read_text(), r"LLM_API_KEY=\n")

    def test_orm_has_no_document_tables(self):
        orm = (ROOT / "backend/app/models/orm.py").read_text()
        self.assertEqual(sorted(re.findall(r'__tablename__ = "(\w+)"', orm)),
                         ["conversations", "messages", "retrieved_sources", "user_feedback", "users"])

    def test_gitignore_protects_env(self):
        self.assertIn(".env", (ROOT / ".gitignore").read_text().splitlines())


if __name__ == "__main__":
    unittest.main()

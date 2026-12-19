"""Launch the REAL backend (backend.app.main:app_factory -> ai.orchestration.factory.from_env -> real Qdrant store,
hybrid BM25 retrieval, OpenAI-compatible HTTP client) with exactly two substitutions, because this environment has no
Hugging Face / LLM access:
  * SentenceTransformerEmbedder  -> HashingEmbedder (index must be built with `--embedder hashing`)
  * the LLM endpoint             -> a local stub server that quotes passage S1 (or abstains for 'قمر' questions)
For smoke/integration only: the answers prove plumbing, NOT quality.
Usage: python -m tests.integration.e2e_server [port]   (env as in .env.example; LLM_* are filled in here)"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        user = body["messages"][-1]["content"]
        if "قمر" in user.split("السؤال:")[-1]:
            text = "[[INSUFFICIENT_EVIDENCE]]"
        else:
            text = re.search(r'<passage id="S1"[^>]*>\n(.*?)\n</passage>', user, re.S).group(1) + " [S1]."
        out = json.dumps({"model": "stub-llm", "choices": [{"message": {"content": text}}],
                          "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(out)


def main(port: int = 8000) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", 9101), Stub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ.setdefault("LLM_BASE_URL", "http://127.0.0.1:9101/v1")
    os.environ.setdefault("LLM_API_KEY", "stub"); os.environ.setdefault("LLM_MODEL", "stub-llm")
    import ai.embeddings.base as eb
    eb.SentenceTransformerEmbedder = lambda model_id, **kw: eb.HashingEmbedder(256)
    import uvicorn
    uvicorn.run("backend.app.main:app_factory", factory=True, host="127.0.0.1", port=port, log_level="warning",
                proxy_headers=False)   # like Docker: nginx is NOT loopback there, so uvicorn would not trust it; the app decides (TRUST_PROXY)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8000)

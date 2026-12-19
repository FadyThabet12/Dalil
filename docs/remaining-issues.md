# Remaining issues and limits (honest list)

Written after the review/redesign round. "Verified" means it was actually executed; see `STATUS.md` for the evidence.

## Not verified at all
| Item | Why | What to do |
|---|---|---|
| `docker compose up`, `docker build` of any image | No Docker in the review sandbox. Dockerfile steps were emulated instead (clean `npm ci` + build from the lockfile; `pip install ".[public]"` with only `pyproject.toml` present, then importing `backend.app.main`). The `ml` extra (torch, sentence-transformers) was **not** installed. | `docker compose config`, then the Quick Start. Treat the first run as the real test. |
| The real ArabicRAGB dataset and your Qdrant index | Not in the upload (`data/raw` and `data/processed` only contain `.gitkeep`); Hugging Face is unreachable from the sandbox. Nothing under `data/` was changed or deleted. | Run the Quick Start indexer. |
| `SentenceTransformerEmbedder`, `load_from_hub`, a real LLM | Need Hugging Face / a provider key. | Run with real credentials. |
| Answer **quality** (retrieval metrics, groundedness, dialect failures) | Still unmeasured. All end-to-end runs used an 18-passage synthetic corpus, a hashing embedder and a stub LLM: they prove plumbing only. | `scripts/evaluate_*.py` on real data. |
| GitHub Actions workflows | YAML parses; Actions semantics not run. `backend-tests.yml` and `integration-tests.yml` were rewritten this round. | Push a branch and watch CI. |
| Prometheus / Grafana / MLflow / DVC / Ragas / CrossEncoder paths | Never executed. | Exercise when you enable them. |
| Browsers other than headless Chromium 158 (Linux) | Safari, Firefox, mobile browsers, real phones were not tested. | Manual pass on your target browsers. |

## Behaviour you should know about
- **Scope gate is OFF until calibrated** (`/api/v1/ready` reports `scope_gate: uncalibrated`). Out-of-scope refusals then rely on the model abstaining, citation enforcement and the grounding check. Run `scripts/calibrate_scope.py`.
- **Rate limiter and answer cache are per process.** More than one backend replica means separate counters/caches (Redis would fix it).
- **nginx was tested at 1.24 (apt), not the 1.27 image.** The config uses nothing version-specific, but it was not run in the real image.
- `scripts/build_corpus.py` writes `data/processed/*` *before* the data gate runs. A failed gate stops indexing (the `&&` chain in compose), but the rejected files stay on disk and the backend reads `passages.jsonl` for BM25 at startup.
- The backend image downloads the embedding model into `/srv/.hf`, which is not a volume, so it re-downloads whenever the container is recreated, and the first start may outlast the 120 s `start_period`.
- The `monitoring` profile mounts `deployment/monitoring/metrics_token`, which is not in the repo (it is git-ignored). Create the file first, otherwise Docker creates a directory in its place.
- The legacy login/conversation/admin backend is still not served; its tests pass but it is not exercised over HTTP.

## Deliberate differences from the reference image
- **Image-upload button: not built.** The project is "no login, no upload" (enforced by `tests/security/test_scope_guards.py`) and no backend can read images. A button that does nothing would be worse than none.
- **Microphone: built, but browser-dependent.** It uses the browser's Web Speech API (`ar-SA`), appears only where supported, and was tested with a mocked recognizer, not real speech. In Chrome the audio is processed by Google's service; the tooltip says it depends on the browser.
- **"ملخص سريع / تحليل مصادر / بحث موثق" are display modes**, not API modes. They change how the *same* response is shown (answer only / all sources expanded with similarity bars / answer with citations). The request is always just `{question}`.
- The nav item printed "الميرات" in the reference is implemented as **"الميزات"** (Features); it looks like a typo in the mock-up. The footer says **ArabicRAGB** (the real dataset name), not "ArabicRAG".
- The logo is a new SVG built in code (compass in orbit + live Arabic text), not a trace of the reference artwork. Colours and layout were matched by eye against a screenshot, not pixel-diffed.

## Bugs found and fixed this round (all verified)
1. **Per-IP rate limit was one global limit behind nginx** (nginx did not forward the client IP; the backend saw the nginx container for everyone). Reproduced with two source IPs through nginx; fixed by `proxy_set_header X-Forwarded-For $remote_addr` + `TRUST_PROXY=1` in compose. A spoofed `X-Forwarded-For` does not bypass the limit.
2. `npm run typecheck` failed (`node:fs` types) and one frontend test failed (ambiguous query). Both fixed.
3. Horizontal overflow at 320 px (header). Fixed, re-checked in a browser.
4. Low text contrast in light mode (teal/gold badges ≈ 3.3:1). Now ≥ 4.8:1.
5. `qdrant-client` was unpinned while compose pins server 1.12.4 (newest client warns "incompatible"). Pinned to `>=1.12,<1.14`; live tests pass with no warning.
6. Frontend image would copy the host's `node_modules` over the container's (no `.dockerignore`); added. `package-lock.json` generated (the Dockerfile and CI now use `npm ci`).
7. CSP lacked `font-src` (self-hosted fonts) and the page used an inline-script-free theme bootstrap; both handled. Added `Permissions-Policy` for the microphone.
8. CI: unpinned ruff failed on 154 findings under its new defaults → explicit rule set + pinned version; CI did not install FastAPI/httpx; the integration job had a TODO and an exit-code escape hatch → real tests now.
9. 3 dead-code lint findings.

## Suspected but disproved
- Chunk indexing with non-UUID Qdrant point IDs: `chunk_id` is already a UUID; verified against a real Qdrant.

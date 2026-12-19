"""Diagnose the LLM endpoint from the same environment the backend uses (reads LLM_* from the environment).
Prints the exact failure (HTTP status, error type, a short response excerpt); never prints the API key.
  Local:   python scripts/check_llm.py
  Docker:  Get-Content scripts/check_llm.py | docker compose exec -T backend python -      (PowerShell)
"""
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
key, model = os.getenv("LLM_API_KEY", ""), os.getenv("LLM_MODEL", "")
url = base + "/chat/completions"
print(f"URL   : {url}\nMODEL : {model or '(EMPTY!)'}\nKEY   : {'set, %d chars' % len(key) if key else '(EMPTY!)'}")
if not key or not model:
    sys.exit("LLM_API_KEY and LLM_MODEL must both be set.")
# The Arabic question is written as \u escapes on purpose: this script is often piped through PowerShell
# (Get-Content ... | docker compose exec ... python -), which can turn literal Arabic into "?????" before Python sees it.
QUESTION = "\u0645\u0627 \u0639\u0627\u0635\u0645\u0629 \u0645\u0635\u0631\u061f"   # "What is the capital of Egypt?"
CAIRO = "\u0627\u0644\u0642\u0627\u0647\u0631\u0629"
# Use the SAME output budget as the backend: reasoning models (e.g. gpt-oss) spend part of it on hidden "thinking", and a
# tiny budget yields an empty answer even though the HTTP call succeeded.
max_tokens = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "700"))
body = json.dumps({"model": model, "max_tokens": max_tokens, "temperature": 0, "messages": [
    {"role": "system", "content": "Answer in Arabic, in one short sentence."}, {"role": "user", "content": QUESTION}]}).encode()
# Same User-Agent as the backend (ai/generation/llm.py): the default Python-urllib one is blocked by some providers' Cloudflare.
UA = "dalil-rag/0.1 (+https://github.com/FadyThabet12/Dalil)"
for name, val in (("LLM_MODEL", model), ("LLM_API_KEY", key), ("LLM_BASE_URL", base)):
    if val != val.strip() or val.startswith(("=", "'", '"')) or val.endswith(("'", '"')) or " " in val.strip():
        print(f"WARN  : {name} looks malformed (stray '=', quote or space). Check the line in .env: it must be NAME=value with one '='.")
req = urllib.request.Request(url, data=body, method="POST", headers={
    "Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA, "Authorization": f"Bearer {key}"})
clean = lambda s: s.replace(key, "***")  # noqa: E731
t0 = time.monotonic()
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode())
    ch = data["choices"][0]; text = ch["message"].get("content") or ""; u = data.get("usage") or {}
    think = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    print(f"HTTP  : {r.status} in {time.monotonic() - t0:.1f}s | max_tokens={max_tokens} | finish_reason={ch.get('finish_reason')} | "
          f"completion_tokens={u.get('completion_tokens')} | reasoning_tokens={think}")
    print(f"REPLY : {text!r}")
    if text.strip():
        print("CHECK : the reply %s Cairo, as expected for the test question." % ("mentions" if CAIRO in text else "does NOT mention"))
    if not text.strip():
        print("EMPTY : the call worked but produced no text. With a reasoning model this means the token budget was used up by thinking:\n"
              "        raise LLM_MAX_OUTPUT_TOKENS in .env (try 2000), recreate the backend, and run this check again.")
    elif ch.get("finish_reason") == "length":
        print("WARN  : the answer was cut off (finish_reason=length). Consider a higher LLM_MAX_OUTPUT_TOKENS.")
    else:
        print("OK    : the endpoint, key, model name and token budget all work.")
except urllib.error.HTTPError as e:
    msg_body = clean(e.read().decode(errors="replace"))[:400]
    print(f"FAIL  : HTTP {e.code} after {time.monotonic() - t0:.1f}s\n{msg_body}")
    msg = {401: "-> wrong/expired API key", 404: "-> wrong LLM_BASE_URL path or LLM_MODEL name (check for a stray '=' or quotes)",
           429: "-> rate limit or no credit/quota", 400: "-> the request was rejected: usually a wrong LLM_MODEL name"}.get(e.code, "")
    if e.code == 403:
        msg = ("-> 'error code: 1010' is Cloudflare blocking the client signature (not your key); a different network/VPN can also trigger it"
               if "1010" in msg_body else "-> key not allowed for this model/project, or the provider blocks your region/network")
    print(msg)
except ssl.SSLError as e:
    print(f"FAIL  : TLS error after {time.monotonic() - t0:.1f}s: {e}")
except Exception as e:  # noqa: BLE001  (diagnostic tool: show whatever happened)
    print(f"FAIL  : {type(e).__name__} after {time.monotonic() - t0:.1f}s: {clean(str(e))[:300]}")
    print("-> network path to the provider is failing (blocked/unstable connection, wrong host, or http vs https)")
"""Provider-independent LLM interface + OpenAI-compatible HTTP adapter (stdlib only)."""
from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Mapping, Protocol


class LLMError(RuntimeError):
    pass


# urllib's default "Python-urllib/3.x" User-Agent is blocked outright by some providers' Cloudflare front doors
# (HTTP 403 "error code: 1010", e.g. Groq) before the API key is even looked at. Identify ourselves explicitly.
USER_AGENT = "dalil-rag/0.1 (+https://github.com/FadyThabet12/Dalil)"


@dataclass(frozen=True)
class LLMConfig:
    provider: str = "openai_compatible"
    base_url: str = "https://api.openai.com/v1"
    api_key: str = field(default="", repr=False)   # never printed
    model: str = ""
    temperature: float = 0.0
    max_output_tokens: int = 700
    timeout_s: float = 30.0
    max_retries: int = 2
    retry_backoff_s: float = 1.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "LLMConfig":
        e = os.environ if env is None else env
        return cls(
            provider=e.get("LLM_PROVIDER", "openai_compatible"),
            base_url=e.get("LLM_BASE_URL", "https://api.openai.com/v1"),
            api_key=e.get("LLM_API_KEY", ""),
            model=e.get("LLM_MODEL", ""),
            temperature=float(e.get("LLM_TEMPERATURE", "0.0")),
            max_output_tokens=int(e.get("LLM_MAX_OUTPUT_TOKENS", "700")),
            timeout_s=float(e.get("LLM_TIMEOUT_S", "30")),
            max_retries=int(e.get("LLM_MAX_RETRIES", "2")),
        )

    def public_dict(self) -> dict:
        """Safe for admin dashboards: no secrets."""
        return {"provider": self.provider, "base_url": self.base_url, "model": self.model,
                "temperature": self.temperature, "max_output_tokens": self.max_output_tokens}


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    usage: Mapping[str, int] | None
    latency_s: float


class LLMClient(Protocol):
    def generate(self, system: str, user: str) -> LLMResult: ...


class OpenAICompatibleClient:
    """POST {base_url}/chat/completions. Works with OpenAI and compatible gateways."""

    def __init__(self, cfg: LLMConfig):
        if not cfg.model:
            raise ValueError("LLM_MODEL is not configured")
        self.cfg = cfg

    def generate(self, system: str, user: str) -> LLMResult:
        body = json.dumps({
            "model": self.cfg.model, "temperature": self.cfg.temperature,
            "max_tokens": self.cfg.max_output_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }).encode()
        req = urllib.request.Request(
            self.cfg.base_url.rstrip("/") + "/chat/completions", data=body, method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": USER_AGENT,
                     "Authorization": f"Bearer {self.cfg.api_key}"})
        last: Exception | None = None
        for attempt in range(self.cfg.max_retries + 1):
            t0 = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=self.cfg.timeout_s) as r:
                    data = json.loads(r.read().decode())
                text = data["choices"][0]["message"]["content"] or ""
                u = data.get("usage") or {}
                usage = {k: int(u[k]) for k in ("prompt_tokens", "completion_tokens", "total_tokens") if k in u} or None
                return LLMResult(text, data.get("model", self.cfg.model), usage, time.monotonic() - t0)
            except urllib.error.HTTPError as e:
                last = e
                if e.code < 500 and e.code != 429:   # client errors are not retryable
                    break
            except (OSError, http.client.HTTPException, KeyError, IndexError, ValueError) as e:
                # OSError covers URLError, TimeoutError, ConnectionResetError...; HTTPException covers RemoteDisconnected /
                # BadStatusLine (a server closing the socket without answering), which urllib does NOT wrap in URLError;
                # ValueError covers JSONDecodeError and UnicodeDecodeError from a non-JSON body.
                last = e
            if attempt < self.cfg.max_retries:
                time.sleep(self.cfg.retry_backoff_s * (2 ** attempt))
        # Safe message: never include headers/keys.
        raise LLMError(f"LLM request failed: {type(last).__name__}")
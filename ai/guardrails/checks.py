"""Input guardrails (C4: 'PII scan, injection check'). Rate limiting lives in the API layer.
PII is MASKED before the question reaches retrieval, the LLM, the cache key, logs or traces."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ai.prompts.rag_ar import detect_injection

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NATIONAL_ID = re.compile(r"(?<!\d)[23]\d{13}(?!\d)")                 # Egyptian national id: 14 digits, starts with 2/3
_CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
_PHONE_EG = re.compile(r"(?<!\d)(?:\+?20|0)?1[0125]\d{8}(?!\d)")
_PHONE_INTL = re.compile(r"\+\d[\d\s-]{8,14}\d")
_EXTRA_INJECTION = [re.compile(p, re.IGNORECASE) for p in (
    r"(reveal|show|print|repeat|display)\s+(me\s+)?(your|the)\s+(system\s+)?(prompt|instructions)",
    r"(اطبع|اعرض|اكشف|كرر)\s+(لي\s+)?(تعليماتك|الأوامر|البرومبت|التعليمات)",
    r"developer mode|jailbreak|DAN mode")]


def _luhn(num: str) -> bool:
    ds = [int(c) for c in num if c.isdigit()][::-1]
    return len(ds) >= 13 and sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(ds)) % 10 == 0


@dataclass(frozen=True)
class GuardrailResult:
    clean_question: str
    blocked: str | None = None        # None | "injection" | "invalid"
    pii: tuple[str, ...] = ()         # kinds found (never the values)


def scan_question(text: str) -> GuardrailResult:
    t = (text or "").translate(_AR_DIGITS).strip()
    if not any(c.isalpha() for c in t):
        return GuardrailResult(t, "invalid")
    if detect_injection(t) or any(p.search(t) for p in _EXTRA_INJECTION):
        return GuardrailResult(t, "injection")
    kinds: list[str] = []

    def mask(pattern: re.Pattern, label: str, check=None) -> None:
        nonlocal t
        def repl(m: re.Match) -> str:
            if check and not check(m.group(0)):
                return m.group(0)
            if label not in kinds: kinds.append(label)
            return f"[{label}]"
        t = pattern.sub(repl, t)

    mask(_EMAIL, "EMAIL")
    mask(_NATIONAL_ID, "ID")
    mask(_CARD, "CARD", _luhn)
    mask(_PHONE_EG, "PHONE")
    mask(_PHONE_INTL, "PHONE")
    return GuardrailResult(t, None, tuple(kinds))

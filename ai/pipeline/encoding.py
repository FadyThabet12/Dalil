"""Diagnose Arabic mojibake (e.g. 'Ø§Ù„Ù...'). DIAGNOSTIC only: never auto-rewrite stored data.

The classic cause is UTF-8 bytes decoded as cp1252/latin-1: by a console/terminal code page (PowerShell), by
PowerShell 5.1's Invoke-RestMethod when the response has no `charset`, or by a file opened with the wrong encoding."""
from __future__ import annotations

import re

_ARABIC = re.compile("[\u0600-\u06FF]")
_SUSPECT = re.compile("[\u00C3\u00D8\u00D9\u00DA\u00DB][\u0080-\u00BF\u0152\u0153\u0160\u0161\u0178\u017D\u017E\u2018-\u203A\u20AC\u2122]")


def try_repair(s: str) -> str | None:
    """Return the text re-decoded as UTF-8 if (and only if) that yields Arabic; else None."""
    for enc in ("cp1252", "latin-1"):
        try:
            fixed = s.encode(enc).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if _ARABIC.search(fixed):
            return fixed
    return None


def looks_like_mojibake(s: str) -> bool:
    """True for text that has no Arabic letters but contains mojibake lead-byte patterns AND re-decodes to Arabic."""
    return not _ARABIC.search(s) and bool(_SUSPECT.search(s)) and try_repair(s) is not None


def check_bytes(raw: bytes) -> dict:
    """Facts about a file/response body: BOM, strict-UTF-8 validity, Arabic presence, mojibake suspicion."""
    out = {"bom": raw.startswith(b"\xef\xbb\xbf"), "utf8_valid": True, "has_arabic": False, "mojibake_suspect": False}
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        out["utf8_valid"] = False
        return out
    out["has_arabic"] = bool(_ARABIC.search(text))
    out["mojibake_suspect"] = looks_like_mojibake(text)
    return out

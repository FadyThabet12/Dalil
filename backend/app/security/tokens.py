"""JWT (HS256) via PyJWT. Algorithm is pinned on decode; secret must be strong."""
from __future__ import annotations

import time

import jwt

from backend.app.domain import Unauthorized

ALGO = "HS256"


def create_token(user_id: int, secret: str, expires_minutes: int, now: float | None = None) -> str:
    if len(secret) < 16:
        raise ValueError("JWT secret too short")
    t = int(now if now is not None else time.time())
    return jwt.encode({"sub": str(user_id), "iat": t, "exp": t + expires_minutes * 60}, secret, algorithm=ALGO)


def decode_token(token: str, secret: str) -> int:
    try:
        data = jwt.decode(token, secret, algorithms=[ALGO], options={"require": ["exp", "sub"]})
        return int(data["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise Unauthorized("invalid or expired token") from None

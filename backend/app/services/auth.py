from __future__ import annotations

import re

from backend.app.domain import Conflict, Unauthorized, User, ValidationFailed
from backend.app.repositories.base import Repo
from backend.app.security.passwords import hash_password, verify_password
from backend.app.security.tokens import create_token, decode_token

_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
_DUMMY = hash_password("timing-equalizer")   # verify against this when the user doesn't exist


class AuthService:
    def __init__(self, repo: Repo, secret: str, expire_minutes: int = 60, admin_emails: tuple[str, ...] = ()):
        self.repo, self.secret, self.expire, self.admins = repo, secret, expire_minutes, admin_emails

    def register(self, email: str, full_name: str, password: str) -> User:
        email = email.strip().lower()
        if not _EMAIL.match(email) or len(email) > 254: raise ValidationFailed("invalid email")
        if not 1 <= len(full_name.strip()) <= 100: raise ValidationFailed("invalid name")
        if not 8 <= len(password) <= 128: raise ValidationFailed("password must be 8-128 characters")
        if self.repo.get_user_by_email(email): raise Conflict("email already registered")
        return self.repo.add_user(email, full_name.strip(), hash_password(password),
                                  "admin" if email in self.admins else "user")

    def login(self, email: str, password: str) -> str:
        u = self.repo.get_user_by_email(email.strip().lower())
        ok = verify_password(password, u.password_hash if u else _DUMMY)
        if not u or not ok:
            raise Unauthorized("invalid credentials")     # same message for both cases
        return create_token(u.id, self.secret, self.expire)

    def authenticate(self, token: str) -> User:
        u = self.repo.get_user(decode_token(token, self.secret))
        if not u: raise Unauthorized("user no longer exists")
        return u

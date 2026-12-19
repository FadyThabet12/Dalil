from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Mapping

_WEAK = {"", "change-me", "change-me-to-a-long-random-string"}


@dataclass(frozen=True)
class Settings:
    database_url: str = ""
    jwt_secret: str = field(default="", repr=False)
    jwt_expire_minutes: int = 60
    cors_origins: tuple[str, ...] = ()
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "arabicragb_v1"
    qdrant_api_key: str = field(default="", repr=False)
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    admin_emails: tuple[str, ...] = ()
    environment: str = "development"
    manifest_path: str = "data/processed/index_manifest.json"
    reports_dir: str = "mlops/reports"
    top_k: int = 5
    ask_rate_limit_per_min: int = 20
    auth_rate_limit_per_min: int = 10
    metrics_token: str = field(default="", repr=False)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        e = os.environ if env is None else env
        csv = lambda k: tuple(x.strip().lower() if k == "ADMIN_EMAILS" else x.strip()
                              for x in e.get(k, "").split(",") if x.strip())
        return cls(
            database_url=e.get("DATABASE_URL", ""), jwt_secret=e.get("JWT_SECRET", ""),
            jwt_expire_minutes=int(e.get("JWT_EXPIRE_MINUTES", "60")), cors_origins=csv("CORS_ORIGINS"),
            qdrant_url=e.get("QDRANT_URL", "http://qdrant:6333"),
            qdrant_collection=e.get("QDRANT_COLLECTION", "arabicragb_v1"),
            qdrant_api_key=e.get("QDRANT_API_KEY", ""),
            embedding_model=e.get("EMBEDDING_MODEL", cls.embedding_model), admin_emails=csv("ADMIN_EMAILS"),
            environment=e.get("ENVIRONMENT", "development"),
            manifest_path=e.get("INDEX_MANIFEST_PATH", cls.manifest_path),
            reports_dir=e.get("REPORTS_DIR", cls.reports_dir), top_k=int(e.get("TOP_K", "5")),
            ask_rate_limit_per_min=int(e.get("ASK_RATE_LIMIT_PER_MIN", "20")),
            auth_rate_limit_per_min=int(e.get("AUTH_RATE_LIMIT_PER_MIN", "10")),
            metrics_token=e.get("METRICS_TOKEN", ""),
        )

    def production_problems(self) -> list[str]:
        """Refuse to boot in production with unsafe config."""
        p = []
        if self.environment == "production":
            if self.jwt_secret in _WEAK or len(self.jwt_secret) < 32: p.append("JWT_SECRET weak/short")
            if not self.cors_origins or "*" in self.cors_origins: p.append("CORS_ORIGINS must be explicit")
            if not self.database_url: p.append("DATABASE_URL missing")
            if not self.metrics_token: p.append("METRICS_TOKEN missing")
        return p

    def public_production_problems(self) -> list[str]:
        """Public (no-login) mode needs no JWT/DB, but must not run wide open in production."""
        p = []
        if self.environment == "production":
            if not self.cors_origins or "*" in self.cors_origins: p.append("CORS_ORIGINS must be explicit")
            if not self.metrics_token: p.append("METRICS_TOKEN missing")
        return p

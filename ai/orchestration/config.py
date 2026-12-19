"""Runtime RAG policy. Library defaults are permissive (backwards compatible); `from_env` defaults are the safe
production policy. Calibrated values live in mlops/baselines/rag_config.json (written by scripts/calibrate_scope.py)."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping


@dataclass(frozen=True)
class RAGConfig:
    min_dense_score: float | None = None   # None = scope gate OFF (uncalibrated)
    rescue_overlap: float = 0.6            # weak dense score is forgiven when this share of question words appear in the evidence
    grounding_mode: str = "off"            # off | flag | strict
    min_support: float = 0.4

    def __post_init__(self):
        if self.grounding_mode not in ("off", "flag", "strict"):
            raise ValueError("grounding_mode must be off|flag|strict")

    @property
    def scope_gate_calibrated(self) -> bool:
        return self.min_dense_score is not None

    @classmethod
    def load(cls, path: str | Path | None = None, env: Mapping[str, str] | None = None) -> "RAGConfig":
        e = os.environ if env is None else env
        vals: dict = {"grounding_mode": "strict"}                       # production default
        p = Path(path or e.get("RAG_CONFIG_PATH", "mlops/baselines/rag_config.json"))
        if p.is_file():
            try:
                vals.update({k: v for k, v in json.loads(p.read_text(encoding="utf-8")).get("config", {}).items()
                             if k in cls.__dataclass_fields__})
            except (OSError, ValueError):
                pass
        if e.get("MIN_DENSE_SCORE"): vals["min_dense_score"] = float(e["MIN_DENSE_SCORE"])
        if e.get("RESCUE_OVERLAP"): vals["rescue_overlap"] = float(e["RESCUE_OVERLAP"])
        if e.get("GROUNDING_MODE"): vals["grounding_mode"] = e["GROUNDING_MODE"]
        if e.get("MIN_SUPPORT"): vals["min_support"] = float(e["MIN_SUPPORT"])
        return cls(**vals)

    def public_dict(self) -> dict:
        return {**asdict(self), "scope_gate_calibrated": self.scope_gate_calibrated}

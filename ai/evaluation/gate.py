"""Quality gate: fail CI if a metric regresses below an ESTABLISHED, MEASURED baseline."""
from __future__ import annotations

import json
from pathlib import Path


def check_gate(current: dict, baseline_path: str | Path, tolerance: float = 0.01) -> tuple[bool, list[str]]:
    p = Path(baseline_path)
    if not p.exists():
        return True, [f"NO BASELINE at {p}: gate not enforced. Establish one from a real run first."]
    base = json.loads(p.read_text(encoding="utf-8"))
    msgs, ok = [], True
    for k, bv in base.get("metrics", {}).items():
        cv = current.get(k)
        if cv is None:
            ok = False; msgs.append(f"{k}: missing in current results")
        elif cv < bv - tolerance:
            ok = False; msgs.append(f"{k}: {cv:.4f} < baseline {bv:.4f} - tol {tolerance}")
    return ok, msgs

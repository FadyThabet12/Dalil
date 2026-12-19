"""Calibrate the out-of-scope gate from DATA (never guessed): pick the relevance threshold that keeps a target share
of known in-scope questions, then report how many known out-of-scope questions it rejects."""
from __future__ import annotations

from typing import Sequence


def auroc(in_scores: Sequence[float], out_scores: Sequence[float]) -> float | None:
    """P(in-scope score > out-of-scope score); 0.5 = no separation. None if either side is empty."""
    if not in_scores or not out_scores:
        return None
    wins = sum((a > b) + 0.5 * (a == b) for a in in_scores for b in out_scores)
    return wins / (len(in_scores) * len(out_scores))


def calibrate_threshold(in_scores: Sequence[float], out_scores: Sequence[float], target_in_scope_pass: float = 0.98) -> dict:
    if not in_scores:
        raise ValueError("need in-scope scores")
    if not 0 < target_in_scope_pass <= 1:
        raise ValueError("target_in_scope_pass must be in (0, 1]")
    s = sorted(in_scores)
    idx = min(len(s) - 1, int((1 - target_in_scope_pass) * len(s) + 1e-9))   # epsilon: 0.1*50 must be 5, not 4.999..
    t = s[idx]                                    # >= target share of in-scope questions score at or above t
    pass_in = sum(x >= t for x in in_scores) / len(in_scores)
    out = {"threshold": t, "in_scope_pass_rate": pass_in, "n_in_scope": len(in_scores), "n_out_of_scope": len(out_scores),
           "auroc": auroc(in_scores, out_scores)}
    out["out_of_scope_reject_rate"] = (sum(x < t for x in out_scores) / len(out_scores)) if out_scores else None
    return out

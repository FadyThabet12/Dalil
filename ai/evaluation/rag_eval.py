"""End-to-end RAG evaluation on the golden set. Higher is better unless marked (lower).
Metric definitions
  answer_rate            answerable questions whose status is 'answered'
  false_refusal_rate(lower) answerable questions that were refused (1 - answer_rate)
  gold_in_sources_rate   answerable questions whose gold passage was among the passages shown to the LLM
  gold_cited_rate        answered questions whose answer cites the gold passage
  mean_grounding_score   mean sentence-level lexical support of answers (heuristic; needs grounding_mode != off)
  unsupported_sentence_rate(lower) removed-or-flagged sentences / all sentences (heuristic)
  correct_refusal_rate   unanswerable questions that were refused (any refusal status)
  hallucinated_answer_rate(lower) unanswerable questions that received an answer
  p50/p95 latency, tokens, cost, cache_hit_rate, error_rate(lower)
NOT measured here: answer correctness / faithfulness by a judge (needs an LLM judge or human review)."""
from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Sequence

from ai.orchestration.rag import RAGOrchestrator


def _rate(n: float, d: float) -> float | None:
    return (n / d) if d else None


def _pct(xs: list[float], p: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    return s[min(len(s) - 1, int(p * len(s)))]


def evaluate_golden(rag: RAGOrchestrator, items: Sequence[dict]) -> dict:
    """items: {"type": "answerable"|"unanswerable", "query": str, "gold": [ids], "dialect": str|None}"""
    if not items:
        raise ValueError("empty golden set")
    ans = [i for i in items if i["type"] == "answerable"]
    una = [i for i in items if i["type"] == "unanswerable"]
    errors = answered = gold_src = gold_cited = cache_hits = tokens = removed = sentences = 0
    sup_scores: list[float] = []
    lat: list[float] = []
    cost = 0.0
    per_dialect: dict[str, list[int]] = defaultdict(lambda: [0, 0])      # dialect -> [answered, total]

    def account(r) -> None:
        nonlocal cache_hits, tokens, cost
        lat.append(r.timings.get("total_s", 0.0))
        cache_hits += bool(r.flags.get("cache_hit"))
        tokens += (r.response.token_usage or {}).get("total_tokens", 0)
        cost += r.response.generation_metadata.get("cost_usd", 0.0) or 0.0

    for it in ans:
        d = per_dialect[str(it.get("dialect"))]
        d[1] += 1
        try:
            r = rag.answer(it["query"])
        except Exception:
            errors += 1
            continue
        gold = set(it["gold"])
        gold_src += bool(gold & {p.passage_id for p in r.sources})
        account(r)
        if r.status == "answered":
            answered += 1; d[0] += 1
            gold_cited += bool(gold & set(r.response.cited_passage_ids))
        g = r.flags.get("grounding")
        if g:
            sup_scores.append(g["score"]); removed += g["removed_sentences"]; sentences += g["sentences"]
    refused_ok = halluc = 0
    for it in una:
        try:
            r = rag.answer(it["query"])
        except Exception:
            errors += 1
            continue
        refused_ok += r.status != "answered"
        halluc += r.status == "answered"
        account(r)
    return {
        "n_answerable": len(ans), "n_unanswerable": len(una), "errors": errors, "error_rate": errors / len(items),
        "answer_rate": _rate(answered, len(ans)), "false_refusal_rate": _rate(len(ans) - answered, len(ans)),
        "gold_in_sources_rate": _rate(gold_src, len(ans)), "gold_cited_rate": _rate(gold_cited, answered),
        "mean_grounding_score": statistics.fmean(sup_scores) if sup_scores else None,
        "unsupported_sentence_rate": _rate(removed, sentences),
        "correct_refusal_rate": _rate(refused_ok, len(una)), "hallucinated_answer_rate": _rate(halluc, len(una)),
        "latency_p50_s": _pct(lat, 0.5), "latency_p95_s": _pct(lat, 0.95), "total_tokens": tokens,
        "total_cost_usd": round(cost, 6), "cache_hit_rate": _rate(cache_hits, len(items) - errors),
        "answer_rate_by_dialect": {k: _rate(v[0], v[1]) for k, v in sorted(per_dialect.items())},
    }

"""Generation evaluation (Member 4): deterministic checks + optional Ragas.
Faithfulness / answer relevance need an LLM judge (Ragas) and are NOT computed by the
deterministic part. Never report them unless `ragas_scores` actually ran."""
from __future__ import annotations

from typing import Sequence

from ai.contracts import EvalQuery
from ai.orchestration.rag import RAGOrchestrator


def evaluate_generation(rag: RAGOrchestrator, answerable: Sequence[EvalQuery],
                        unanswerable: Sequence[str] = ()) -> dict:
    if not answerable and not unanswerable:
        raise ValueError("nothing to evaluate")
    out: dict = {"n_answerable": len(answerable), "n_unanswerable": len(unanswerable)}
    if answerable:
        gold_cited = declined = invalid_markers = total_markers = errors = 0
        lat, tok = [], 0
        for q in answerable:
            try:
                r = rag.answer(q.query)
            except Exception:
                errors += 1; continue
            inv = len(r.flags.get("invalid_citation_markers", []))
            invalid_markers += inv
            total_markers += inv + len(r.response.cited_passage_ids)
            declined += r.response.insufficient_evidence
            gold_cited += bool(set(q.relevant_passage_ids) & set(r.response.cited_passage_ids))
            lat.append(r.timings.get("total_s", 0.0))
            tok += (r.response.token_usage or {}).get("total_tokens", 0)
        done = len(answerable) - errors
        out.update({
            "errors": errors,
            "gold_cited_rate": gold_cited / done if done else None,       # answer cites the gold passage
            "answerable_declined_rate": declined / done if done else None,
            "invalid_marker_rate": invalid_markers / total_markers if total_markers else 0.0,
            "mean_total_latency_s": sum(lat) / len(lat) if lat else None,
            "total_tokens": tok,
        })
    if unanswerable:
        # Correct behaviour = decline (or at least never cite invalid sources).
        declined = sum(rag.answer(q).response.insufficient_evidence for q in unanswerable)
        out["unanswerable_decline_rate"] = declined / len(unanswerable)
    return out


def ragas_scores(samples: list[dict]) -> dict:
    """samples: [{question, answer, contexts, ground_truth}]. Requires `ragas` and a judge LLM
    configured per Ragas docs. NOT exercised offline: verify the API of your installed version."""
    from ragas import evaluate  # lazy
    from datasets import Dataset
    res = evaluate(Dataset.from_list(samples))
    return dict(res)

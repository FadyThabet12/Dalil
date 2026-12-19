"""RAG orchestrator (C4: request handler -> guardrails -> retriever -> reranker -> LLM client -> citation enforcer).
Order of defences against hallucination / out-of-scope questions:
 1 guardrails (PII masked, injection blocked)  2 answer cache  3 retrieval  4 SCOPE GATE (calibrated relevance)
 5 strict prompt + model abstention token      6 citation enforcement  7 sentence-level GROUNDING check
Every refusal carries a machine-readable status and reason; refusals never call (or never trust) the LLM."""
from __future__ import annotations

import dataclasses
import time
from dataclasses import dataclass, field

from ai.context.builder import ContextConfig, build_context
from ai.contracts import GenerationRequest, GenerationResponse, RetrievedPassage
from ai.generation.citations import validate_citations
from ai.generation.grounding import check_grounding, lexical_overlap
from ai.generation.llm import LLMClient
from ai.guardrails.checks import scan_question
from ai.observability.tracer import Tracer, estimate_cost_usd
from ai.orchestration.cache import AnswerCache
from ai.orchestration.config import RAGConfig
from ai.preprocessing.arabic import normalize_arabic
from ai.prompts.rag_ar import INSUFFICIENT_TOKEN, PROMPT_VERSION, build_prompt

OUT_OF_SCOPE_MESSAGE = "عذرًا، هذا السؤال خارج نطاق البيانات التي أملكها، لذلك لا أستطيع الإجابة عنه."
INSUFFICIENT_MESSAGE = "لا تتوفر في البيانات معلومات كافية للإجابة عن هذا السؤال بدقة."
UNSAFE_MESSAGE = "لا يمكنني تنفيذ هذا الطلب. اطرح سؤالًا عن محتوى البيانات المتاحة."
MAX_QUESTION_CHARS = 1000

# status: answered | out_of_scope | insufficient_evidence | unsafe
_STATUS = {"no_context": "out_of_scope", "scope_gate": "out_of_scope", "model_declined": "out_of_scope",
           "no_valid_citations": "insufficient_evidence", "ungrounded": "insufficient_evidence", "unsafe": "unsafe"}
_MESSAGE = {"out_of_scope": OUT_OF_SCOPE_MESSAGE, "insufficient_evidence": INSUFFICIENT_MESSAGE, "unsafe": UNSAFE_MESSAGE}


@dataclass
class RAGResult:
    response: GenerationResponse
    sources: tuple[RetrievedPassage, ...]        # everything shown to the LLM
    cited_sources: tuple[RetrievedPassage, ...]  # subset validated as cited
    timings: dict[str, float] = field(default_factory=dict)
    flags: dict[str, object] = field(default_factory=dict)
    status: str = "answered"
    trace: dict | None = None


class RAGOrchestrator:
    def __init__(self, retriever, llm: LLMClient, context_cfg: ContextConfig | None = None,
                 require_citations: bool = True, config: RAGConfig | None = None, cache: AnswerCache | None = None,
                 cache_namespace: str = "", tracer: Tracer | None = None,
                 price_in_per_m: float = 0.0, price_out_per_m: float = 0.0):
        self.retriever, self.llm = retriever, llm
        self.context_cfg, self.require_citations = context_cfg or ContextConfig(), require_citations
        self.cfg, self.cache, self.tracer = config or RAGConfig(), cache, tracer or Tracer()
        self.cache_namespace = f"{PROMPT_VERSION}|{self.cfg.public_dict()}|{cache_namespace}"
        self.price_in, self.price_out = price_in_per_m, price_out_per_m

    def answer(self, question: str) -> RAGResult:
        q = (question or "").strip()
        if not q:
            raise ValueError("question is empty")
        if len(q) > MAX_QUESTION_CHARS:
            raise ValueError("question too long")
        trace, t0 = self.tracer.start(), time.monotonic()
        timings: dict[str, float] = {}
        flags: dict[str, object] = {}
        try:
            return self._answer(q, trace, t0, timings, flags)
        finally:
            trace.attrs.update({"status": flags.get("status"), "reason": flags.get("insufficient_reason"),
                                "cache_hit": bool(flags.get("cache_hit"))})
            self.tracer.finish(trace)

    # ------------------------------------------------------------------
    def _answer(self, q: str, trace, t0: float, timings: dict, flags: dict) -> RAGResult:
        def refuse(reason: str, sources=(), meta=None, usage=None) -> RAGResult:
            status = _STATUS[reason]
            flags.update({"insufficient_reason": reason, "status": status})
            timings["total_s"] = time.monotonic() - t0
            res = RAGResult(GenerationResponse(_MESSAGE[status], (), status != "unsafe",
                                               {"prompt_version": PROMPT_VERSION, **(meta or {})}, usage),
                            tuple(sources), (), timings, flags, status, trace.summary())
            self._store(key, res)
            return res

        with trace.span("guardrails"):
            g = scan_question(q)
        if g.blocked == "invalid":
            raise ValueError("question has no readable text")
        key = None
        if g.blocked == "injection":
            flags["guardrail"] = "injection"
            return refuse("unsafe")
        q = g.clean_question
        if g.pii:
            flags["pii_masked"] = list(g.pii)

        if self.cache is not None:
            key = AnswerCache.key(normalize_arabic(q), self.cache_namespace)
            hit = self.cache.get(key)
            if hit is not None:
                flags.update({"cache_hit": True, "status": hit.status,
                              "insufficient_reason": hit.flags.get("insufficient_reason")})
                timings["total_s"] = time.monotonic() - t0
                return dataclasses.replace(hit, timings=timings, flags={**hit.flags, **flags}, trace=trace.summary())

        with trace.span("retrieve"):
            rwith = getattr(self.retriever, "retrieve_with_signals", None)
            retrieved, signals = rwith(q) if rwith else (self.retriever.retrieve(q), {})
        timings["retrieval_s"] = trace.spans.get("retrieve", 0.0)
        with trace.span("context"):
            ctx = build_context(retrieved, self.context_cfg)
        flags["dropped_context"] = dict(ctx.dropped)
        flags["signals"] = {**signals}
        top1 = signals.get("dense_top1")
        if top1 is not None:
            trace.attrs["dense_top1"] = round(float(top1), 4)

        if not ctx.passages:
            return refuse("no_context")

        # ---- scope gate: weak semantic match AND weak lexical overlap => the data cannot answer this ----
        if self.cfg.min_dense_score is not None and top1 is not None and top1 < self.cfg.min_dense_score:
            overlap = lexical_overlap(q, [p.text for p in ctx.passages[:3]])
            flags["signals"]["lexical_overlap"] = round(overlap, 3)
            if overlap < self.cfg.rescue_overlap:
                return refuse("scope_gate", ctx.passages)

        req = GenerationRequest(q, ctx.passages, PROMPT_VERSION)
        prompt = build_prompt(req)
        flags["injection_flagged_ids"] = list(prompt.injection_flagged_ids)
        with trace.span("llm"):
            res = self.llm.generate(prompt.system, prompt.user)
        timings["generation_s"] = res.latency_s
        cost = estimate_cost_usd(res.usage, self.price_in, self.price_out)
        meta = {"prompt_version": PROMPT_VERSION, "model": res.model, "cost_usd": round(cost, 6)}
        trace.attrs.update({"tokens": (res.usage or {}).get("total_tokens"), "cost_usd": round(cost, 6)})

        if INSUFFICIENT_TOKEN in res.text:
            return refuse("model_declined", ctx.passages, meta, res.usage)

        cites = validate_citations(res.text, prompt.alias_to_passage_id)
        flags["invalid_citation_markers"] = list(cites.invalid_markers)
        if not cites.cited_passage_ids and self.require_citations:
            return refuse("no_valid_citations", ctx.passages, meta, res.usage)

        answer_text = cites.clean_answer
        if self.cfg.grounding_mode != "off":
            with trace.span("grounding"):
                alias_text = {a: next(p.text for p in ctx.passages if p.passage_id == pid)
                              for a, pid in prompt.alias_to_passage_id.items()}
                rep = check_grounding(answer_text, alias_text, self.cfg.min_support)
            flags["grounding"] = {"score": round(rep.score, 3), "sentences": len(rep.sentences), "removed_sentences": len(rep.removed),
                                  "bad_numbers": sorted({n for s in rep.removed for n in s.bad_numbers})}
            trace.attrs["grounding_score"] = round(rep.score, 3)
            if rep.removed and self.cfg.grounding_mode == "strict":
                answer_text = rep.kept_text()
                if not answer_text:
                    return refuse("ungrounded", ctx.passages, meta, res.usage)
                cites = validate_citations(answer_text, prompt.alias_to_passage_id)
                if not cites.cited_passage_ids and self.require_citations:
                    return refuse("no_valid_citations", ctx.passages, meta, res.usage)

        by_id = {p.passage_id: p for p in ctx.passages}
        timings["total_s"] = time.monotonic() - t0
        flags["status"] = "answered"
        result = RAGResult(
            GenerationResponse(cites.clean_answer, cites.cited_passage_ids, False, meta, res.usage),
            ctx.passages, tuple(by_id[i] for i in cites.cited_passage_ids), timings, flags, "answered", trace.summary())
        self._store(key, result)
        return result

    def _store(self, key, result: RAGResult) -> None:
        if self.cache is not None and key is not None:
            self.cache.set(key, result)

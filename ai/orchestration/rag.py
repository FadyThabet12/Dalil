"""RAG orchestrator (Member 4): wires Members 1-3 together. Online path only."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from ai.context.builder import ContextConfig, build_context
from ai.contracts import GenerationRequest, GenerationResponse, RetrievedPassage
from ai.generation.citations import validate_citations
from ai.generation.llm import LLMClient
from ai.prompts.rag_ar import INSUFFICIENT_TOKEN, PROMPT_VERSION, build_prompt
from ai.retrieval.retriever import Retriever

INSUFFICIENT_MESSAGE = "لا تتوفر في المصادر المسترجعة معلومات كافية للإجابة عن هذا السؤال."
MAX_QUESTION_CHARS = 1000


@dataclass
class RAGResult:
    response: GenerationResponse
    sources: tuple[RetrievedPassage, ...]       # everything shown to the LLM
    cited_sources: tuple[RetrievedPassage, ...]  # subset validated as cited
    timings: dict[str, float] = field(default_factory=dict)
    flags: dict[str, object] = field(default_factory=dict)


class RAGOrchestrator:
    def __init__(self, retriever: Retriever, llm: LLMClient,
                 context_cfg: ContextConfig | None = None, require_citations: bool = True):
        self.retriever, self.llm = retriever, llm
        self.context_cfg, self.require_citations = context_cfg or ContextConfig(), require_citations

    def answer(self, question: str) -> RAGResult:
        q = (question or "").strip()
        if not q:
            raise ValueError("question is empty")
        if len(q) > MAX_QUESTION_CHARS:
            raise ValueError("question too long")
        t0 = time.monotonic()
        retrieved = self.retriever.retrieve(q)
        t1 = time.monotonic()
        ctx = build_context(retrieved, self.context_cfg)
        timings = {"retrieval_s": t1 - t0}
        flags: dict[str, object] = {"dropped_context": dict(ctx.dropped)}

        def insufficient(reason: str, meta: dict | None = None, usage=None) -> RAGResult:
            flags["insufficient_reason"] = reason
            timings["total_s"] = time.monotonic() - t0
            return RAGResult(
                GenerationResponse(INSUFFICIENT_MESSAGE, (), True,
                                   {"prompt_version": PROMPT_VERSION, **(meta or {})}, usage),
                ctx.passages, (), timings, flags)

        if not ctx.passages:                       # nothing to ground on: do not call the LLM
            return insufficient("no_context")

        req = GenerationRequest(q, ctx.passages, PROMPT_VERSION)
        prompt = build_prompt(req)
        flags["injection_flagged_ids"] = list(prompt.injection_flagged_ids)
        res = self.llm.generate(prompt.system, prompt.user)
        timings["generation_s"] = res.latency_s
        meta = {"prompt_version": PROMPT_VERSION, "model": res.model}

        if INSUFFICIENT_TOKEN in res.text:
            return insufficient("model_declined", meta, res.usage)

        cites = validate_citations(res.text, prompt.alias_to_passage_id)
        flags["invalid_citation_markers"] = list(cites.invalid_markers)
        if not cites.cited_passage_ids and self.require_citations:
            return insufficient("no_valid_citations", meta, res.usage)

        by_id = {p.passage_id: p for p in ctx.passages}
        timings["total_s"] = time.monotonic() - t0
        return RAGResult(
            GenerationResponse(cites.clean_answer, cites.cited_passage_ids, False, meta, res.usage),
            ctx.passages, tuple(by_id[i] for i in cites.cited_passage_ids), timings, flags)

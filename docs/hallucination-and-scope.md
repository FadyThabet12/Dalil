# Hallucination control and out-of-scope answers
Seven layers, in order. A refusal never shows "evidence" and never calls the LLM unless the earlier layers passed.
1. **Guardrails**: personal data (email, phone, national ID, Luhn-valid cards) is masked before anything else sees it; prompt-injection / "reveal your prompt" questions get status `unsafe`.
2. **Cache**: identical (normalised) questions are answered from memory; the key includes index, prompt and policy versions.
3. **Hybrid retrieval**: vectors + BM25 (+ optional reranker).
4. **Scope gate** (`min_dense_score`): if the best semantic match is weak **and** few question words appear in the evidence, the answer is `out_of_scope`: "this question is outside the data I have". No LLM call.
5. **Strict prompt v2** (`rag-ar-v2`): evidence-only, per-sentence citations, do not invent numbers/names, explicit abstention token, two in-prompt examples (answerable and unanswerable).
6. **Citation enforcement**: unknown `[S#]` markers are stripped; an answer with no valid citation is refused (`insufficient_evidence`).
7. **Grounding check** (`GROUNDING_MODE=strict`): every sentence must be lexically supported by the passages it cites, and every number must occur in them; unsupported sentences are removed, and if nothing is left the answer is refused (`ungrounded`).

Statuses: `answered` (green) · `out_of_scope` (amber) · `insufficient_evidence` (orange) · `unsafe` (red).

## Make the scope gate real (one-time, then after every embedding/corpus change)
The threshold depends on the embedding model, so it is **calibrated, never guessed**. Until you do this the gate is OFF (`/ready` reports `scope_gate: uncalibrated`) and out-of-scope detection relies on layers 5-7.
```
copy data\evaluation\unanswerable_starter.txt data\evaluation\unanswerable.txt   # then REVIEW and extend to 30+ questions the corpus truly cannot answer
python scripts/calibrate_scope.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
```
It keeps 98% of known in-scope (dev) questions and reports how many out-of-scope questions are rejected plus the AUROC (0.5 = the model cannot tell them apart; then rely on the other layers or a better embedder). It writes `mlops/baselines/rag_config.json`, which the backend loads at start-up.

## Honest limits
The grounding check is a lexical heuristic: it is strong against invented numbers/names/facts, weaker for heavy paraphrase (it can over-remove). Calibrate `MIN_SUPPORT` on the golden set (`scripts/evaluate_rag.py` reports `unsupported_sentence_rate`, `false_refusal_rate`, `hallucinated_answer_rate`). Faithfulness by an LLM judge / human review is still not measured.

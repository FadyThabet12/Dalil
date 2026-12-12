# MLOps workflow
1. `python scripts/inspect_dataset.py` → pin SHA in `params.yaml` and `.env`.
2. `dvc repro` (stages: build_corpus → index → eval_retrieval). Configure a remote: `dvc remote add -d storage <s3://...|gdrive://...>`; commit `dvc.lock`, never `data/`.
3. Compare embedding models: run `scripts/evaluate_retrieval.py --embedder <model> --split dev` per model (and `--reranker <id>` for with/without). Each run logs params (dataset SHA, model, top-k, reranker, corpus hash), metrics and git SHA to MLflow, or to `mlops/experiments/*.json` if MLflow is absent, and writes `mlops/reports/*.json`.
4. Test split: only `--final`, once, for final numbers. `select_queries` raises otherwise.
5. Generation: `scripts/evaluate_generation.py` (real LLM calls). Deterministic metrics: gold_cited_rate, invalid_marker_rate, unanswerable_decline_rate, latency, tokens. Faithfulness / answer relevance require `ai.evaluation.generation.ragas_scores` (needs ragas + judge LLM; not run yet).
6. Baselines: after a real run, copy the metrics you accept into `mlops/baselines/retrieval_baseline.json` (`{"metrics": {"recall@5": ...}}`). `scripts/quality_gate.py` then blocks regressions > 0.01. With no baseline the gate says so and does not enforce.
Evaluation caveat: relevance is synthetic (record's own passage); multi-hop queries are under-credited.

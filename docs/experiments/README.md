# Experiments
**No experiments have been run yet; this table is intentionally empty. Never add a row that was not produced by a script run.**

Protocol: `scripts/evaluate_retrieval.py` on `--split dev` (carved from train, deterministic). Every run writes a unique
`mlops/reports/<experiment_id>.json` (+ `_failures.jsonl`), never overwritten; `*_latest.json` is only for the CI gate.
Use `--split test --final` once, at the end, for the final reported numbers. Do not tune on test.

Metric definitions (binary relevance; "relevant" = the record's own passage): Recall@K = fraction of relevant passages in the top K;
Hit Rate@K = 1 if any relevant passage is in the top K; Precision@K = relevant in top K / K (max 1/K here); MRR@K = mean of 1/rank of
the first relevant passage in the top K; nDCG@K = DCG/IDCG with gain 1/log2(rank+1). Higher is better for all of these; latency and
error rate: lower is better.

| experiment_id | embedder | mode | stem | reranker | query-normalised | split | R@5 | R@10 | MRR@10 | nDCG@10 | latency ms | failed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| _(none yet)_ | | | | | | | | | | | | |

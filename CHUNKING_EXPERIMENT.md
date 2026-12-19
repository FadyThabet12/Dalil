# Chunking experiment (dev-only, experiment code; production pipeline untouched)

New: ai/chunking/*, ai/retrieval/chunk_retriever.py, ai/evaluation/chunk_metrics.py, scripts/evaluate_chunking.py,
tests/unit/test_chunking.py, tests/unit/test_chunk_retrieval.py.
Appended (additive only): PreparedChunk in ai/contracts.py; index_chunks()/ChunkIndexManifest in ai/pipeline/indexing/indexer.py.
NOT touched: index_passages, Retriever, HybridRetriever, context builder, dvc.yaml, params.yaml, Qdrant.

PowerShell (from D:\BUA\ADIP\arabic-document-intelligence, after `python scripts/build_corpus.py` produced data/processed/):
  [Console]::OutputEncoding=[Text.Encoding]::UTF8; $env:PYTHONIOENCODING="utf-8"; $env:PYTHONDONTWRITEBYTECODE="1"
  python -m unittest discover -s tests -t .
  python scripts/evaluate_chunking.py --embedder sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
Outputs go to %TEMP%\dalil_chunking (report.json, summary.md, per_query_rankings.json, embedding cache). Nothing is written into the repo.
Check first in the console: "[tokenizer]" line (max_seq_length, num_special_tokens) and the "[regression]" line.

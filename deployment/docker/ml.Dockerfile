# Offline data/indexing jobs (developer-run): build corpus, index Qdrant, run evaluations.
FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
RUN pip install --no-cache-dir ".[ml,mlops]" "torch" --extra-index-url https://download.pytorch.org/whl/cpu
COPY ai ./ai
COPY mlops ./mlops
COPY scripts ./scripts
ENV PYTHONPATH=/srv

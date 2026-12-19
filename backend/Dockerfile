FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
ENV PIP_DEFAULT_TIMEOUT=300 PIP_RETRIES=10
RUN --mount=type=cache,target=/root/.cache/pip \
    for i in 1 2 3 4 5 6; do \
      pip install ".[public,ml]" torch --extra-index-url https://download.pytorch.org/whl/cpu && exit 0; \
      echo "retry $i"; sleep 5; \
    done; exit 1
COPY ai ./ai
COPY backend ./backend
ENV PYTHONPATH=/srv PYTHONUNBUFFERED=1 HF_HOME=/srv/.hf
RUN useradd -m app && mkdir -p /srv/.hf && chown -R app /srv
USER app
EXPOSE 8000
CMD ["uvicorn", "--factory", "backend.app.main:app_factory", "--host", "0.0.0.0", "--port", "8000"]

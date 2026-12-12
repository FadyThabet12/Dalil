FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml .
RUN pip install --no-cache-dir ".[backend,ml]" "torch" --extra-index-url https://download.pytorch.org/whl/cpu
COPY ai ./ai
COPY backend ./backend
ENV PYTHONPATH=/srv PYTHONUNBUFFERED=1
RUN useradd -m app && chown -R app /srv
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic -c backend/alembic.ini upgrade head && uvicorn --factory backend.app.main:app_factory --host 0.0.0.0 --port 8000"]

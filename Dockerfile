# Sprint 1 minimal Docker skeleton (spec §3.5, S1-4).
# Single-stage, Python-only. The multi-stage Node/frontend build stage lands in
# Sprint 9 (idea.md §11). Run with a bind mount: ./db:/app/db (not a named
# volume), so the SQLite file lives on the host filesystem.
FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY backend/ /app/backend/

RUN cd /app/backend && uv sync --frozen

EXPOSE 8000

CMD ["uv", "run", "--project", "/app/backend", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]
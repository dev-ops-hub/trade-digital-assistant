# Single-stage Python-only skeleton (Sprint 1)
# Full multi-stage build with frontend lands in Sprint 9.
FROM python:3.12-slim

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Copy backend project
COPY backend/ /app/backend/

# Install dependencies
RUN cd /app/backend && uv sync --frozen

EXPOSE 8000

CMD ["uv", "run", "--project", "/app/backend", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]

FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY backend/ /app/backend/
RUN cd /app/backend && uv sync --frozen --no-dev
EXPOSE 8000
CMD ["uv", "run", "--frozen", "--no-dev", "--project", "/app/backend", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]

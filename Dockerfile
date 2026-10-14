# Single-stage Python-only skeleton (Sprint 1)
# Full multi-stage build with frontend lands in Sprint 9.
FROM python:3.12-slim

# Unprivileged runtime user. Override at build time to match the host owner of
# the bind-mounted ./db directory on Linux (see "Running" below), e.g.
#   docker build --build-arg APP_UID=$(id -u) --build-arg APP_GID=$(id -g) .
ARG APP_UID=1000
ARG APP_GID=1000

# No .pyc writes at runtime (code dir is root-owned/read-only to the app user);
# uv-installed bytecode is compiled at build time instead.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/backend/.venv/bin:${PATH}"

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Copy backend project (stays root-owned: the app user can read but not modify code)
COPY backend/ /app/backend/

# Install dependencies at build time (as root) into /app/backend/.venv
RUN cd /app/backend && uv sync --frozen

# Dedicated user/group. /app/db is the ONLY path the app writes to (SQLite DB +
# WAL/SHM files); it is chowned to the app user so it also works without a mount.
RUN groupadd --gid "${APP_GID}" app \
    && useradd --uid "${APP_UID}" --gid "${APP_GID}" --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin app \
    && mkdir -p /app/db \
    && chown app:app /app/db

USER app:app

EXPOSE 8000

# Run uvicorn straight from the prebuilt venv: no `uv run` at start-up, so nothing
# is synced/written outside /app/db and the container needs no network or HOME.
# Running:
#   mkdir -p db
#   docker run -d -p 8000:8000 -v "$(pwd)/db:/app/db" --env-file .env <image>
# Linux hosts: ./db must be writable by the container UID. Either build with
# --build-arg APP_UID/APP_GID set to your ids, or add `--user "$(id -u):$(id -g)"`
# to docker run (works with any UID; the app needs no HOME or other writable path).
# Docker Desktop (macOS/Windows) maps bind-mount ownership automatically.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]

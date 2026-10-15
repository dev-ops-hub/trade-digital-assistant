# Multi-stage build (Sprint 9): Node builds the static export, Python serves it.
# Single image, single container, single port (8000).

# ---- Stage 1: build the Next.js static export --------------------------------
FROM node:20-slim AS frontend
WORKDIR /build/frontend
# package-lock.json is committed, so installs are reproducible (D1)
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
# -> /build/frontend/out

# ---- Stage 2: Python runtime (no Node, no Next.js server) --------------------
FROM python:3.12-slim

# Unprivileged runtime user. Override at build time to match the host owner of
# the bind-mounted ./db directory on Linux, e.g.
#   docker build --build-arg APP_UID=$(id -u) --build-arg APP_GID=$(id -g) .
ARG APP_UID=1000
ARG APP_GID=1000

# No .pyc writes at runtime (code dir is root-owned/read-only to the app user);
# uv-installed bytecode is compiled at build time instead.
# LITELLM_LOCAL_MODEL_COST_MAP: use litellm's bundled price map instead of fetching it from
# GitHub at import time, so start-up needs no network (FR-9.9, TC-9.27).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    LITELLM_LOCAL_MODEL_COST_MAP=True \
    PATH="/app/backend/.venv/bin:${PATH}"

WORKDIR /app

RUN pip install --no-cache-dir uv

# Backend project stays root-owned: the app user can read but not modify code.
COPY backend/ /app/backend/

# Dependencies are installed at build time into /app/backend/.venv (no network at start).
RUN cd /app/backend && uv sync --frozen

# Static export, resolved by app.main as Path(__file__).resolve().parents[2]/frontend/out (D2).
COPY --from=frontend /build/frontend/out /app/frontend/out

# Dedicated user/group. /app/db is the ONLY writable path (SQLite DB + WAL/SHM);
# it is chowned so it also works without a bind mount.
RUN groupadd --gid "${APP_GID}" app \
    && useradd --uid "${APP_UID}" --gid "${APP_GID}" --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin app \
    && mkdir -p /app/db \
    && chown app:app /app/db

USER app:app

EXPOSE 8000

# uvicorn runs straight from the prebuilt venv on PATH: no package sync at start,
# so the container needs no network or HOME. Use scripts/start_mac.sh or
# scripts/start_windows.ps1 to build and run with the ./db bind mount.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]

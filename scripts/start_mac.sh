#!/usr/bin/env bash
# Build (if needed) and start the Trade Digital Assistant container.
# Usage: scripts/start_mac.sh [--build]
set -euo pipefail

NAME="trade-digital-assistant"
URL="http://localhost:8000"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

BUILD=0
for arg in "$@"; do
  case "$arg" in
    --build) BUILD=1 ;;
    *) echo "error: unknown argument '$arg' (usage: start_mac.sh [--build])" >&2; exit 2 ;;
  esac
done

if [ ! -f "$ROOT/.env" ]; then
  echo "error: $ROOT/.env not found; create it (see idea.md section 5) and re-run" >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "error: Docker is not available (is it installed and is the daemon running?)" >&2
  exit 1
fi

# Create the bind-mount source as the invoking user, never let Docker create it.
mkdir -p "$ROOT/db"

if [ "$BUILD" -eq 1 ] || ! docker image inspect "$NAME" >/dev/null 2>&1; then
  docker build -t "$NAME" "$ROOT"
fi

RUNNING="$(docker ps -q -f "name=^${NAME}\$")"
if [ "$BUILD" -eq 0 ] && [ -n "$RUNNING" ]; then
  echo "$NAME is already running"
  echo "$URL"
  exit 0
fi

# Replace any running (after --build) or stopped container.
EXISTING="$(docker ps -a -q -f "name=^${NAME}\$")"
if [ -n "$EXISTING" ]; then
  docker stop "$NAME" >/dev/null 2>&1 || true
  docker rm "$NAME" >/dev/null
fi

# Native Linux: run as the invoking user so the container can write ./db at any uid.
# Docker Desktop (macOS) maps bind-mount ownership and needs no flag.
USER_ARGS=()
if [ "$(uname -s)" = "Linux" ]; then
  USER_ARGS=(--user "$(id -u):$(id -g)")
fi

if ! docker run -d --name "$NAME" -p 8000:8000 -v "$ROOT/db:/app/db" \
    ${USER_ARGS[@]+"${USER_ARGS[@]}"} --env-file "$ROOT/.env" "$NAME" >/dev/null; then
  docker rm "$NAME" >/dev/null 2>&1 || true
  echo "error: failed to start $NAME (is port 8000 in use?)" >&2
  exit 1
fi

echo "$URL"

#!/usr/bin/env bash
# Stop and remove the Trade Digital Assistant container. Never touches ./db.
# Usage: scripts/stop_mac.sh
set -euo pipefail

NAME="trade-digital-assistant"

if ! docker info >/dev/null 2>&1; then
  echo "error: Docker is not available (is it installed and is the daemon running?)" >&2
  exit 1
fi

EXISTING="$(docker ps -a -q -f "name=^${NAME}\$")"
if [ -n "$EXISTING" ]; then
  docker stop "$NAME" >/dev/null 2>&1 || true
  docker rm "$NAME" >/dev/null
  echo "$NAME stopped and removed"
else
  echo "$NAME is not running"
fi

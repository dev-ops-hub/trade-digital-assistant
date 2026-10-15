"""Minimal path setup so tests under scripts/tests can import backend modules.

Backend modules are imported without a package prefix (`app.main`, `portfolio.snapshots`, `db`),
so `backend/` must be on sys.path. Run with `cd backend && uv run pytest ../scripts/tests`
(the backend venv provides fastapi/httpx).
"""
from __future__ import annotations

import sys
from pathlib import Path

_BACKEND = str(Path(__file__).resolve().parents[2] / "backend")
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

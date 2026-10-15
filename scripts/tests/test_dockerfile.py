"""Static checks on the Dockerfile and .dockerignore (Sprint 9: TC-9.1, 9.32, 9.34)."""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _instructions(text: str) -> list[str]:
    """Dockerfile instructions with comments removed and continuations joined."""
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    return [s.strip() for s in re.sub(r"\\\s*\n", " ", "\n".join(lines)).splitlines() if s.strip()]


def _dockerfile() -> list[str]:
    return _instructions((REPO_ROOT / "Dockerfile").read_text())


def test_TC_9_1_dockerfile_is_two_stage_node_then_python():
    ins = _dockerfile()
    froms = [i for i in ins if i.upper().startswith("FROM ")]
    assert len(froms) == 2, froms
    assert froms[0].split()[1] == "node:20-slim"
    assert froms[1].split()[1] == "python:3.12-slim"
    assert "node" not in froms[1].lower().replace("python", "")  # final stage has no node base
    copies = [i for i in ins if i.upper().startswith("COPY") and "--from=" in i]
    assert len(copies) == 1, copies
    joined = "\n".join(ins)
    assert "npm run build" in joined
    assert "uv sync --frozen" in joined
    # the node stage must come first and the export is copied to the D2 location
    assert "/app/frontend/out" in copies[0]


def test_TC_9_32_dockerignore_excludes_tool_dirs_and_root_db_only():
    lines = [
        ln.strip()
        for ln in (REPO_ROOT / ".dockerignore").read_text().splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    for required in ("**/node_modules", "**/.next", "**/.venv", "**/__pycache__", "db/"):
        assert required in lines, f"{required} missing from .dockerignore"
    for ln in lines:
        bare = ln.rstrip("/")
        assert bare not in ("**/db", "db/**", "backend/db", "backend/db/**"), (
            f"{ln!r} would exclude the backend/db Python package"
        )
        assert not re.fullmatch(r"\*\*/db/?", ln), ln


def test_TC_9_34_final_stage_non_root_and_direct_uvicorn_cmd():
    ins = _dockerfile()
    last_from = max(i for i, s in enumerate(ins) if s.upper().startswith("FROM "))
    final = ins[last_from:]
    text = "\n".join(final)
    assert "ARG APP_UID=1000" in final
    assert "ARG APP_GID=1000" in final
    assert re.search(r"PYTHONDONTWRITEBYTECODE=1", text)

    idx_sync = next(i for i, s in enumerate(final) if "uv sync --frozen" in s)
    idx_user = next(i for i, s in enumerate(final) if s.upper().startswith("USER "))
    idx_cmd = next(i for i, s in enumerate(final) if s.upper().startswith("CMD "))
    assert final[idx_user] == "USER app:app"
    assert idx_sync < idx_user < idx_cmd

    argv = json.loads(final[idx_cmd][len("CMD "):])
    assert argv[0] == "uvicorn"
    assert "uv" not in argv and "run" not in argv
    assert "uv run --no-sync" not in "\n".join(ins)

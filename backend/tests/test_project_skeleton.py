"""TC-1.1 / TC-1.23 — backend project skeleton assertions.

TC-1.1: `backend/pyproject.toml` declares `fastapi` and `uvicorn`, and
        `backend/uv.lock` exists (committed lockfile).
TC-1.23: the committed lockfile is what gates the frozen-lock failure; here we
        assert the lock present so a missing/stale lock is caught at CI time.
"""

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def test_TC_1_1_pyproject_declares_fastapi_and_uvicorn_and_lock_exists():
    pyproject = BACKEND_DIR / "pyproject.toml"
    assert pyproject.exists(), "backend/pyproject.toml missing"

    text = pyproject.read_text()
    assert "fastapi" in text
    assert "uvicorn" in text

    for name in ("fastapi", "uvicorn", "pydantic"):
        assert f'"{name}' in text or f"{name}>=" in text, (
            f"pyproject.toml must declare dependency {name!r}"
        )


def test_TC_1_23_uv_lock_exists_committed():
    # The frozen-lock failure path (EC-1.7) is exercised manually/in CI via
    # `uv sync --frozen`. This test asserts the lockfile required for it exists,
    # so a checkout that drops it cannot silently resolve a fresh lock.
    lock = BACKEND_DIR / "uv.lock"
    assert lock.exists(), "backend/uv.lock missing (must be committed)"
    assert lock.stat().st_size > 0, "backend/uv.lock is empty"


def test_pyproject_declares_uv_managed_lock_environment():
    pyproject = BACKEND_DIR / "pyproject.toml"
    text = pyproject.read_text()
    # ADR-005: uv manages the project with a lockfile + pyproject.toml.
    assert "requires-python" in text
    assert '">=3.12"' in text
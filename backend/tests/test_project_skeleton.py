"""TC-1.1: Project skeleton assertions."""
from pathlib import Path


class TestProjectSkeleton:
    def test_pyproject_toml_has_dependencies(self):
        """FR-1.1, AC-1.1, AC-1.3: pyproject.toml declares fastapi, uvicorn."""
        pyproject = Path(__file__).parents[1] / "pyproject.toml"
        assert pyproject.exists(), "pyproject.toml not found"
        text = pyproject.read_text()
        assert "fastapi" in text, "pyproject.toml missing fastapi dependency"
        assert "uvicorn" in text, "pyproject.toml missing uvicorn dependency"

    def test_uv_lock_exists(self):
        """FR-1.1, AC-1.1: uv.lock is committed."""
        lock = Path(__file__).parents[1] / "uv.lock"
        assert lock.exists(), "uv.lock not found — run 'uv lock'"

    def test_db_subpackage_exists(self):
        """FR-1.1, FR-1.4, AC-1.3: backend/db/ subpackage exists."""
        db_init = Path(__file__).parents[1] / "db" / "__init__.py"
        assert db_init.exists(), "backend/db/__init__.py not found"

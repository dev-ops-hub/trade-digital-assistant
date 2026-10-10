import subprocess
import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def test_TC_1_1_pyproject_declares_deps_and_lock_exists():
    data = tomllib.loads((BACKEND / "pyproject.toml").read_text())
    deps = " ".join(data["project"]["dependencies"]).lower()
    assert "fastapi" in deps
    assert "uvicorn" in deps
    assert (BACKEND / "uv.lock").is_file()
    assert (BACKEND / "db" / "__init__.py").is_file()


def test_TC_1_23_frozen_sync_fails_on_stale_lock(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "pyproject.toml").write_text(
        '[project]\nname="x"\nversion="0"\nrequires-python=">=3.12"\ndependencies=["pydantic>=2"]\n'
    )
    # No uv.lock present: --frozen must fail rather than silently resolve.
    result = subprocess.run(
        ["uv", "sync", "--frozen"], check=False, cwd=proj, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert not (proj / "uv.lock").exists()

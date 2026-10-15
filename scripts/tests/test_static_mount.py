"""Sprint 9 (D6, D9): conditional static mount in backend/app/main.py.

TC-9.28 .. TC-9.31. Run from the backend venv: `cd backend && uv run pytest ../scripts/tests`.

`_STATIC` is computed at import time from `__file__`, so each test executes a copy of
`app/main.py` placed in a temporary repo layout (`<tmp>/backend/app/main.py`, optional
`<tmp>/frontend/out/index.html`). The copy is loaded under a private module name, so the real
`app.main` module and its state are never reloaded or modified. Sibling imports (`app.api.health`,
`portfolio.routes`, ...) still resolve to the real backend packages.
"""
from __future__ import annotations

import asyncio
import difflib
import importlib.util
import itertools
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from starlette.routing import Match, Mount

REPO = Path(__file__).resolve().parents[2]
MAIN_PY = REPO / "backend" / "app" / "main.py"
INDEX_HTML = "<html><body>tda-index-marker</body></html>"
_counter = itertools.count()


def _load_app(tmp_path: Path, *, with_export: bool, source: str | None = None):
    root = tmp_path / f"layout{next(_counter)}"
    (root / "backend" / "app").mkdir(parents=True)
    target = root / "backend" / "app" / "main.py"
    target.write_text(source if source is not None else MAIN_PY.read_text())
    if with_export:
        (root / "frontend" / "out").mkdir(parents=True)
        (root / "frontend" / "out" / "index.html").write_text(INDEX_HTML)
    name = f"_tda_main_copy_{next(_counter)}"
    spec = importlib.util.spec_from_file_location(name, target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def _route_keys(app):
    return [(type(r).__name__, getattr(r, "path", None)) for r in app.routes]


def _first_full_match(app, path: str):
    scope = {"type": "http", "path": path, "root_path": "", "method": "GET", "headers": []}
    for route in app.routes:
        match, _ = route.matches(scope)
        if match == Match.FULL:
            return route
    return None


def test_tc_9_28_mount_serves_index_and_leaves_api_unshadowed(tmp_path):
    app = _load_app(tmp_path, with_export=True)
    client = TestClient(app)

    r = client.get("/")
    assert r.status_code == 200
    assert "tda-index-marker" in r.text

    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

    # TestClient buffers infinite SSE bodies, so check routing and the handler's media type instead
    stream_route = _first_full_match(app, "/api/stream/prices")
    assert stream_route is not None and not isinstance(stream_route, Mount)
    from stream.routes import stream_prices
    from market_data.cache import PriceCache

    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(price_cache=PriceCache())))
    response = asyncio.run(stream_prices(request))
    assert response.media_type == "text/event-stream"

    assert isinstance(app.routes[-1], Mount) and app.routes[-1].path == ""
    assert all(not isinstance(r, Mount) for r in app.routes[:-1])


def test_tc_9_29_app_starts_without_export_dir(tmp_path):
    app = _load_app(tmp_path, with_export=False)
    client = TestClient(app)
    assert client.get("/").status_code == 404
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_tc_9_30_route_set_absent_vs_present(tmp_path):
    source = MAIN_PY.read_text()
    marker = "\n_STATIC ="
    assert marker in source, "static mount block not found in app/main.py"
    pre_mount_source = source.split(marker)[0] + "\n"

    pre_mount = _route_keys(_load_app(tmp_path, with_export=False, source=pre_mount_source))
    absent_app = _load_app(tmp_path, with_export=False)
    absent = _route_keys(absent_app)
    assert not any(isinstance(r, Mount) for r in absent_app.routes)
    assert not any(getattr(r, "path", None) in ("/", "") for r in absent_app.routes)
    assert absent == pre_mount

    present_app = _load_app(tmp_path, with_export=True)
    present = _route_keys(present_app)
    assert present[:-1] == pre_mount
    assert len(present) == len(pre_mount) + 1
    assert isinstance(present_app.routes[-1], Mount)

    r = TestClient(present_app).get("/api/does-not-exist")
    assert r.status_code == 404
    assert "tda-index-marker" not in r.text


# ---- TC-9.31: app/main.py diff guard --------------------------------------------------------

EXPECTED_ADDED = [
    "from pathlib import Path",
    "from fastapi.staticfiles import StaticFiles",
    "from portfolio.snapshots import ensure_snapshot_task, stop_snapshot_task",
    "ensure_snapshot_task(provider.get_price)",
    "stop_snapshot_task()",
    '_STATIC = Path(__file__).resolve().parents[2] / "frontend" / "out"',
    "if _STATIC.is_dir():",
    'app.mount("/", StaticFiles(directory=_STATIC, html=True), name="static")',
]


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)


def _baseline_main_py() -> str:
    """app/main.py as of origin/main, i.e. the parent of Sprint 9's commit."""
    try:
        r = _git("show", "origin/main:backend/app/main.py")
    except FileNotFoundError:
        pytest.skip("git is not available; cannot read the pre-Sprint-9 app/main.py")
    if r.returncode != 0:
        pytest.skip(f"origin/main:backend/app/main.py not readable ({r.stderr.strip()}); no baseline for TC-9.31")
    return r.stdout


def test_tc_9_31_main_py_has_exactly_the_two_sprint_9_edits():
    baseline = _baseline_main_py()
    current = MAIN_PY.read_text()
    if baseline == current:
        pytest.skip("app/main.py equals origin/main: Sprint 9 is already merged, nothing to diff")

    old = baseline.splitlines()
    new = current.splitlines()
    added: list[str] = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        assert tag == "insert", f"a baseline line was removed or changed: {old[i1:i2]!r} -> {new[j1:j2]!r}"
        added.extend(new[j1:j2])
    added_stripped = [line.strip() for line in added if line.strip()]
    assert sorted(added_stripped) == sorted(EXPECTED_ADDED), f"unexpected added lines: {added_stripped}"

    lines = [line.strip() for line in new]
    last_include = max(i for i, line in enumerate(lines) if line.startswith("app.include_router("))
    assert lines.index("if _STATIC.is_dir():") > last_include, "mount must come after every include_router"
    assert lines.index(_STATIC_LINE) < lines.index("if _STATIC.is_dir():")
    assert lines.index("app.state.market_data_provider = provider") + 1 == lines.index(
        "ensure_snapshot_task(provider.get_price)"
    )
    assert lines.index("ensure_snapshot_task(provider.get_price)") < lines.index("yield")
    assert lines.index("yield") + 1 == lines.index("stop_snapshot_task()")
    assert lines.index("stop_snapshot_task()") + 1 == lines.index("await provider.stop()")
    assert len(re.findall(r"ensure_snapshot_task\(provider\.get_price\)", current)) == 1
    assert len(re.findall(r"stop_snapshot_task\(\)", current)) == 1


_STATIC_LINE = '_STATIC = Path(__file__).resolve().parents[2] / "frontend" / "out"'

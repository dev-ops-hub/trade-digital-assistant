"""Docker-dependent tests for the deploy scripts and the packaged image (Sprint 9).

Covers TC-9.2 .. TC-9.10, 9.12 .. 9.21, 9.25 .. 9.27, 9.33, 9.35, 9.37.

Everything runs against a TEMPORARY COPY of the project (its own db/ and .env with
LLM_MOCK=true), so the real repo's db/ and .env are never touched. The scripts use
the fixed image/container name `trade-digital-assistant`, so the Docker-daemon tests
refuse to run (skip) when that image or container already exists on the host rather
than clobbering it. Test images/containers are removed at module teardown (plain
`docker rm -f` / `docker rmi`: no volume or prune commands).

Marker `docker`: tests that need a running daemon. They skip when the CLI/daemon is
unavailable (same convention as backend/tests/test_docker_skeleton.py, Sprint 1
TC-1.18). Select with `-m docker` / `-m "not docker"`. TC-9.12, TC-9.17 and TC-9.37
use only the docker CLI (or a fake one) and run without a daemon.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
NAME = "trade-digital-assistant"
PROBE_IMAGE = "tda-frontend-probe"
EXTRA_CONTAINERS = ("tda-nonet-test", "tda-uid-test")
URL = "http://localhost:8000"
DOCKER = shutil.which("docker")
BASH = shutil.which("bash") or "/bin/bash"


def _docker(*args: str, check: bool = False, timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(
        [DOCKER or "docker", *args], capture_output=True, text=True, check=check, timeout=timeout
    )


def _daemon_available() -> bool:
    if DOCKER is None:
        return False
    try:
        return _docker("info", timeout=30).returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


DAEMON = _daemon_available()
needs_docker = [
    pytest.mark.docker,
    pytest.mark.skipif(not DAEMON, reason="Docker CLI/daemon not available"),
]
needs_cli = pytest.mark.skipif(DOCKER is None, reason="docker CLI not available")


# --------------------------------------------------------------------------
# project copies and script runners
# --------------------------------------------------------------------------
DEFAULT_ENV = "OPENROUTER_API_KEY=sk-test-123\nMASSIVE_API_KEY=\nLLM_MOCK=true\nMASSIVE_TIER=free\n"


def _copy_scripts(dest: Path) -> None:
    (dest / "scripts").mkdir(parents=True, exist_ok=True)
    for name in ("start_mac.sh", "stop_mac.sh"):
        shutil.copy2(REPO_ROOT / "scripts" / name, dest / "scripts" / name)


def _light_project(tmp_path: Path, env: str | None = DEFAULT_ENV) -> Path:
    """Scripts-only project copy (for tests that never build an image)."""
    root = tmp_path / "proj"
    _copy_scripts(root)
    if env is not None:
        (root / ".env").write_text(env)
    return root


def _full_copy(dest: Path) -> None:
    ignore = shutil.ignore_patterns(
        "node_modules", ".next", "out", ".venv", "__pycache__", "*.pyc", "*.db", "*.db-wal", "*.db-shm",
        ".pytest_cache", "tsconfig.tsbuildinfo",
    )
    for item in ("backend", "frontend"):
        shutil.copytree(REPO_ROOT / item, dest / item, ignore=ignore)
    for f in ("Dockerfile", ".dockerignore"):
        shutil.copy2(REPO_ROOT / f, dest / f)
    _copy_scripts(dest)


def _run_script(root: Path, script: str, *args: str, env: dict | None = None, cwd: str | None = None):
    full_env = {**os.environ, **(env or {})}
    return subprocess.run(
        [BASH, str(root / "scripts" / script), *args],
        capture_output=True, text=True, cwd=cwd or str(root), env=full_env, timeout=1200,
    )


def _start(root: Path, *args: str, **kw):
    return _run_script(root, "start_mac.sh", *args, **kw)


def _stop(root: Path, **kw):
    return _run_script(root, "stop_mac.sh", **kw)


def _http(path: str, *, method: str = "GET", body: dict | None = None, timeout: float = 10):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(URL + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode(), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), {k.lower(): v for k, v in e.headers.items()}


def _wait_health(timeout: float = 90) -> None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            status, _, _ = _http("/api/health", timeout=3)
            if status == 200:
                return
            last = status
        except (urllib.error.URLError, OSError, ConnectionError) as e:
            last = e
        time.sleep(1)
    state = _docker("ps", "-a", "--format", "{{.Names}} {{.Status}} {{.Ports}}").stdout
    logs = _docker("logs", NAME)
    raise AssertionError(f"/api/health never returned 200 (last: {last!r}); containers:\n{state}\n"
                         f"logs:\n{(logs.stdout + logs.stderr)[-2000:]}")


def _running_count() -> int:
    return len(_docker("ps", "-q", "-f", f"name=^{NAME}$").stdout.split())


def _all_count() -> int:
    return len(_docker("ps", "-a", "-q", "-f", f"name=^{NAME}$").stdout.split())


def _image_id() -> str:
    return _docker("images", "-q", NAME).stdout.strip()


def _hash_dir(path: Path) -> dict[str, str]:
    return {
        str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(path.rglob("*")) if p.is_file()
    }


def _sqlite(db: Path, sql: str) -> str:
    r = subprocess.run(["sqlite3", str(db), sql], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _empty_dir(path: Path) -> None:
    """Remove the CONTENTS of path but keep the directory itself: Docker Desktop's file
    sharing can serve a stale handle for a bind-mount source that is deleted and recreated
    between runs (container then fails with 'unable to open database file')."""
    if not path.is_dir():
        return
    for child in path.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def _rm_containers() -> None:
    for n in (NAME, *EXTRA_CONTAINERS):
        _docker("rm", "-f", n)


# --------------------------------------------------------------------------
# fixtures
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def project(tmp_path_factory):
    if not DAEMON:
        pytest.skip("Docker CLI/daemon not available")
    if _docker("image", "inspect", NAME).returncode == 0 or _all_count() > 0:
        pytest.skip(f"image/container '{NAME}' already exists on this host; "
                    "remove it first so the tests do not clobber it")
    if _docker("image", "inspect", PROBE_IMAGE).returncode == 0:
        pytest.skip(f"image '{PROBE_IMAGE}' already exists on this host")
    root = tmp_path_factory.mktemp("tda_project")
    _full_copy(root)
    (root / ".env").write_text(DEFAULT_ENV)
    yield root
    _rm_containers()
    _docker("rmi", NAME)
    _docker("rmi", PROBE_IMAGE)


@pytest.fixture
def fresh(project):
    """Clean slate per test: no containers, empty db/, default .env."""
    _rm_containers()
    _empty_dir(project / "db")
    (project / ".env").write_text(DEFAULT_ENV)
    yield project
    _rm_containers()


def _ensure_image(root: Path) -> None:
    if _docker("image", "inspect", NAME).returncode != 0:
        r = _docker("build", "-t", NAME, str(root))
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]


def _started(root: Path) -> None:
    _ensure_image(root)
    r = _start(root)
    assert r.returncode == 0, r.stdout + r.stderr
    _wait_health()


def _remove_image() -> None:
    _rm_containers()
    _docker("rmi", NAME)


# --------------------------------------------------------------------------
# shims (recording docker wrapper, uname override)
# --------------------------------------------------------------------------
_DOCKER_SHIM = r"""#!/usr/bin/env bash
printf '%s\t' "$@" >> "$SHIM_LOG"; printf '\n' >> "$SHIM_LOG"
if [ "${1:-}" = "run" ]; then
  if [ -d "$SHIM_DBDIR" ]; then echo "RUN_DB_EXISTS=yes" >> "$SHIM_LOG"; else echo "RUN_DB_EXISTS=no" >> "$SHIM_LOG"; fi
fi
if [ "${SHIM_FAKE:-}" = "1" ]; then exit 0; fi
exec "$REAL_DOCKER" "$@"
"""
_UNAME_SHIM = r"""#!/usr/bin/env bash
if [ "${1:-}" = "-s" ] || [ $# -eq 0 ]; then echo "$SHIM_UNAME"; else exec "$REAL_UNAME" "$@"; fi
"""


def _make_shims(tmp_path: Path, root: Path, *, fake: bool, uname: str | None = None) -> tuple[dict, Path]:
    shim_dir = tmp_path / "shims"
    shim_dir.mkdir(exist_ok=True)
    for fname, body in (("docker", _DOCKER_SHIM), ("uname", _UNAME_SHIM)):
        p = shim_dir / fname
        p.write_text(body)
        p.chmod(0o755)
    log = tmp_path / "shim.log"
    log.write_text("")
    env = {
        "PATH": f"{shim_dir}{os.pathsep}{os.environ['PATH']}",
        "SHIM_LOG": str(log),
        "SHIM_DBDIR": str(root / "db"),
        "REAL_DOCKER": DOCKER or "/usr/bin/true",
        "REAL_UNAME": shutil.which("uname") or "/usr/bin/uname",
        "SHIM_FAKE": "1" if fake else "0",
    }
    if uname:
        env["SHIM_UNAME"] = uname
    else:  # pass the real value through
        env["SHIM_UNAME"] = subprocess.run([env["REAL_UNAME"], "-s"], capture_output=True, text=True).stdout.strip()
    return env, log


def _shim_calls(log: Path, verb: str) -> list[list[str]]:
    out = []
    for ln in log.read_text().splitlines():
        parts = ln.rstrip("\t").split("\t")
        if parts and parts[0] == verb:
            out.append(parts)
    return out


# --------------------------------------------------------------------------
# tests that need the Docker daemon
# --------------------------------------------------------------------------
@pytest.mark.docker
class TestWithDaemon:
    pytestmark = needs_docker

    def test_TC_9_2_start_builds_and_runs_container(self, fresh):
        _remove_image()
        r = _start(fresh)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "http://localhost:8000" in r.stdout
        ps = _docker("ps", "--filter", f"name=^{NAME}$", "--format", "{{.Names}} {{.Ports}}").stdout
        assert NAME in ps and "0.0.0.0:8000->8000" in ps, ps
        _wait_health()

    def test_TC_9_3_second_start_is_idempotent_and_does_not_rebuild(self, fresh):
        _started(fresh)
        before = _image_id()
        r = _start(fresh)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "http://localhost:8000" in r.stdout
        assert _image_id() == before
        assert _running_count() == 1 and _all_count() == 1

    def test_TC_9_4_build_flag_rebuilds_and_replaces_container(self, fresh):
        _started(fresh)
        r = _start(fresh, "--build")
        assert r.returncode == 0, r.stdout + r.stderr
        out = r.stdout + r.stderr
        assert any(t in out for t in ("naming to", "exporting", "Successfully built", "DONE", "CACHED")), out[-1500:]
        assert _running_count() == 1 and _all_count() == 1
        cont_img = _docker("inspect", "-f", "{{.Image}}", NAME).stdout.strip()
        img_id = _docker("image", "inspect", "-f", "{{.Id}}", NAME).stdout.strip()
        assert cont_img == img_id

    def test_TC_9_5_db_is_a_bind_mount_not_a_volume(self, fresh):
        _started(fresh)
        mounts = json.loads(_docker("inspect", "-f", "{{json .Mounts}}", NAME).stdout)
        assert len(mounts) == 1, mounts
        m = mounts[0]
        assert m["Type"] == "bind" and m["Destination"] == "/app/db"
        assert m["Source"].endswith("/db")
        assert all(x["Type"] != "volume" for x in mounts)

    def test_TC_9_6_schema_seeded_once_and_unchanged_after_restart(self, fresh):
        _started(fresh)
        db = fresh / "db" / "trade-digital-assistant.db"
        assert db.exists()
        # Query the host file while the container is stopped: SQLite WAL shared memory is
        # not reliable across the Docker Desktop VM boundary, and stop checkpoints the WAL.
        _stop(fresh)
        q = "select count(*) from watchlist; select cash_balance from users_profile;"
        first = _sqlite(db, q)
        assert first.splitlines() == ["10", "10000.0"], first
        _start_and_wait = _start(fresh)
        assert _start_and_wait.returncode == 0
        _wait_health()
        _stop(fresh)
        assert _sqlite(db, q) == first

    def test_TC_9_7_trade_survives_stop_start(self, fresh):
        _started(fresh)
        status, body, _ = _http("/api/portfolio/trade", method="POST",
                                body={"ticker": "AAPL", "side": "buy", "quantity": 1})
        assert status == 200, body
        assert _stop(fresh).returncode == 0
        assert _start(fresh).returncode == 0
        _wait_health()
        status, body, _ = _http("/api/portfolio")
        assert status == 200, body
        pf = json.loads(body)
        pos = [p for p in pf["positions"] if p["ticker"] == "AAPL"]
        assert pos and pos[0]["quantity"] == 1
        assert pf["cash_balance"] < 10000.0

    def test_TC_9_8_health_and_index_served_from_one_port(self, fresh):
        _started(fresh)
        status, body, _ = _http("/api/health")
        assert status == 200 and json.loads(body) == {"status": "ok"}
        status, body, headers = _http("/")
        assert status == 200
        assert "<html" in body.lower()
        assert "text/html" in headers.get("content-type", "")

    def test_TC_9_9_stop_removes_container_and_leaves_db_byte_identical(self, fresh):
        _started(fresh)
        # Stop the container first so the WAL is checkpointed; the check is that the stop
        # SCRIPT (which then removes the container) never alters db/.
        assert _docker("stop", NAME).returncode == 0
        before = _hash_dir(fresh / "db")
        assert before, "db/ should contain the database"
        r = _stop(fresh)
        assert r.returncode == 0, r.stdout + r.stderr
        assert _hash_dir(fresh / "db") == before
        assert _all_count() == 0

    def test_TC_9_10_start_and_stop_are_idempotent(self, fresh):
        _ensure_image(fresh)
        codes = [_stop(fresh).returncode, _stop(fresh).returncode,
                 _start(fresh).returncode, _start(fresh).returncode]
        assert codes == [0, 0, 0, 0]

    def test_TC_9_13_db_created_by_script_and_cwd_independent(self, fresh, tmp_path):
        _ensure_image(fresh)
        shutil.rmtree(fresh / "db", ignore_errors=True)
        env, log = _make_shims(tmp_path, fresh, fake=False)
        r = _start(fresh, env=env, cwd="/")
        assert r.returncode == 0, r.stdout + r.stderr
        lines = log.read_text().splitlines()
        assert "RUN_DB_EXISTS=yes" in lines, lines
        assert (fresh / "db").stat().st_uid == os.getuid()
        _wait_health()

    def test_TC_9_14_stopped_container_is_replaced(self, fresh):
        _ensure_image(fresh)
        assert _docker("create", "--name", NAME, NAME).returncode == 0
        assert _running_count() == 0 and _all_count() == 1
        r = _start(fresh)
        assert r.returncode == 0, r.stdout + r.stderr
        assert _running_count() == 1 and _all_count() == 1

    def test_TC_9_15_port_in_use_fails_without_touching_db(self, fresh, tmp_path):
        _ensure_image(fresh)
        (fresh / "db").mkdir(exist_ok=True)
        (fresh / "db" / "placeholder").write_text("keep")
        before = _hash_dir(fresh / "db")
        blocker = subprocess.Popen([sys.executable, "-m", "http.server", "8000"],
                                   cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.time() + 10
            while time.time() < deadline:
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", 8000)) == 0:
                        break
                time.sleep(0.2)
            r = _start(fresh)
            assert r.returncode != 0, r.stdout + r.stderr
            assert _hash_dir(fresh / "db") == before
            assert _running_count() == 0
        finally:
            blocker.terminate()
            blocker.wait(timeout=10)

    def test_TC_9_16_empty_massive_key_uses_simulator(self, fresh):
        (fresh / ".env").write_text("OPENROUTER_API_KEY=x\nMASSIVE_API_KEY=\nLLM_MOCK=true\n")
        _started(fresh)
        assert _http("/api/health")[0] == 200

    def test_TC_9_18_trade_is_atomic_across_abrupt_stop(self, fresh):
        _started(fresh)
        _http("/api/portfolio/trade", method="POST", body={"ticker": "AAPL", "side": "buy", "quantity": 1})
        _docker("stop", NAME)
        assert _start(fresh).returncode == 0
        _wait_health()
        status, body, _ = _http("/api/portfolio")
        assert status == 200, body
        pf = json.loads(body)
        if pf["positions"]:
            assert len(pf["positions"]) == 1
            pos = pf["positions"][0]
            assert pos["ticker"] == "AAPL" and pos["quantity"] == 1
            assert pf["cash_balance"] == pytest.approx(10000.0 - pos["avg_cost"])
        else:
            assert pf["cash_balance"] == 10000.0

    def test_TC_9_19_final_image_has_no_node_or_npm(self, fresh):
        _ensure_image(fresh)
        assert _docker("run", "--rm", NAME, "sh", "-c", "command -v python").returncode == 0
        assert _docker("run", "--rm", NAME, "sh", "-c", "command -v node").returncode != 0
        assert _docker("run", "--rm", NAME, "sh", "-c", "command -v npm").returncode != 0

    def test_TC_9_20_env_secrets_not_baked_into_image(self, fresh):
        assert "sk-test-123" in (fresh / ".env").read_text()
        _ensure_image(fresh)
        cfg = _docker("image", "inspect", NAME).stdout
        hist = _docker("history", "--no-trunc", NAME).stdout
        assert "sk-test-123" not in cfg and "sk-test-123" not in hist
        grep = _docker("run", "--rm", NAME, "sh", "-c", "grep -rl sk-test-123 /app 2>/dev/null")
        assert grep.returncode == 1 and grep.stdout.strip() == ""

    def test_TC_9_21_sse_stream_served_by_container(self, fresh):
        _started(fresh)
        r = subprocess.run(["curl", "-sN", "-i", "--max-time", "3", f"{URL}/api/stream/prices"],
                           capture_output=True, text=True, timeout=30)
        assert "text/event-stream" in r.stdout.lower()
        assert "data:" in r.stdout

    def test_TC_9_25_build_flag_with_no_image_builds_exactly_once(self, fresh, tmp_path):
        _remove_image()
        env, log = _make_shims(tmp_path, fresh, fake=False)
        r = _start(fresh, "--build", env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        assert len(_shim_calls(log, "build")) == 1
        assert _running_count() == 1

    def test_TC_9_26_exactly_one_uvicorn_process(self, fresh):
        _started(fresh)
        rows = [ln for ln in _docker("top", NAME).stdout.splitlines() if "uvicorn" in ln]
        assert len(rows) == 1, rows

    def test_TC_9_27_starts_with_network_disabled(self, fresh):
        _ensure_image(fresh)
        (fresh / "db").mkdir(exist_ok=True)
        cname = "tda-nonet-test"
        r = _docker("run", "-d", "--name", cname, "--network", "none",
                    "-v", f"{fresh / 'db'}:/app/db", NAME)
        assert r.returncode == 0, r.stderr
        probe = ("import urllib.request; "
                 "print(urllib.request.urlopen('http://localhost:8000/api/health').status)")
        deadline = time.time() + 90
        out = ""
        while time.time() < deadline:
            e = _docker("exec", cname, "python", "-c", probe)
            out = e.stdout.strip()
            if out == "200":
                break
            time.sleep(1)
        lg = _docker("logs", cname)
        assert out == "200", f"{e.stderr[-500:]}\n{(lg.stdout + lg.stderr)[-1500:]}"

    def test_TC_9_33_dockerignore_keeps_host_dirs_out_of_image(self, fresh):
        markers = [fresh / "frontend" / "node_modules" / ".tda-marker", fresh / "backend" / ".venv" / ".tda-marker"]
        placeholder = fresh / "db" / "trade-digital-assistant.db"
        try:
            for m in markers:
                m.parent.mkdir(parents=True, exist_ok=True)
                m.write_text("host")
            placeholder.parent.mkdir(parents=True, exist_ok=True)
            placeholder.write_text("host db")
            b = _docker("build", "--target", "frontend", "-t", PROBE_IMAGE, str(fresh))
            assert b.returncode == 0, b.stderr[-3000:]
            chk = _docker("run", "--rm", PROBE_IMAGE, "sh", "-c",
                          "test ! -e /build/frontend/node_modules/.tda-marker")
            assert chk.returncode == 0
            _docker("rmi", NAME)
            b = _docker("build", "-t", NAME, str(fresh))
            assert b.returncode == 0, b.stderr[-3000:]
            chk = _docker("run", "--rm", NAME, "sh", "-c",
                          "test ! -e /app/backend/.venv/.tda-marker && test -d /app/backend/db "
                          "&& test ! -e /app/db/trade-digital-assistant.db")
            assert chk.returncode == 0, chk.stderr
        finally:
            for m in markers:
                shutil.rmtree(m.parent, ignore_errors=True)

    def test_TC_9_35_image_runs_as_non_root_with_read_only_code(self, fresh):
        _ensure_image(fresh)
        assert _docker("image", "inspect", "-f", "{{.Config.User}}", NAME).stdout.strip() == "app:app"
        cname = "tda-uid-test"
        assert _docker("run", "-d", "--name", cname, NAME).returncode == 0
        status = ""
        for _ in range(30):
            status = _docker("exec", cname, "cat", "/proc/1/status").stdout
            if "Uid:" in status:
                break
            time.sleep(1)
        uid_line = next(ln for ln in status.splitlines() if ln.startswith("Uid:"))
        assert uid_line.split()[1] == "1000", uid_line

        def sh(cmd: str) -> int:
            return _docker("run", "--rm", "--entrypoint", "sh", NAME, "-c", cmd).returncode

        assert sh("touch /app/backend/p") != 0
        assert sh("touch /app/frontend/out/p") != 0
        assert sh("touch /app/db/p && rm /app/db/p") == 0


# --------------------------------------------------------------------------
# tests that do not need a running daemon
# --------------------------------------------------------------------------
def test_TC_9_12_missing_env_file_fails_naming_env(tmp_path):
    root = _light_project(tmp_path, env=None)
    r = _start(root)
    assert r.returncode != 0
    assert ".env" in r.stderr
    assert len(r.stderr.strip().splitlines()) == 1
    assert not (root / "db").exists()  # failed before any side effect: no container started


@needs_cli
def test_TC_9_17_scripts_fail_with_one_line_when_docker_unreachable(tmp_path):
    root = _light_project(tmp_path)
    env = {"DOCKER_HOST": f"unix://{tmp_path}/no-such-docker.sock"}
    for run in (lambda: _start(root, env=env), lambda: _stop(root, env=env)):
        r = run()
        assert r.returncode != 0
        err = r.stderr.strip().splitlines()
        assert len(err) == 1 and "docker" in err[0].lower(), r.stderr


@pytest.mark.parametrize("uname,expect_user", [("Linux", True), ("Darwin", False)])
def test_TC_9_37_user_flag_only_on_linux_and_db_precreated(tmp_path, uname, expect_user):
    root = _light_project(tmp_path)
    env, log = _make_shims(tmp_path, root, fake=True, uname=uname)
    r = _start(root, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    runs = _shim_calls(log, "run")
    assert len(runs) == 1, log.read_text()
    argv = runs[0]
    assert "RUN_DB_EXISTS=yes" in log.read_text().splitlines()
    if expect_user:
        i = argv.index("--user")
        assert argv[i + 1] == f"{os.getuid()}:{os.getgid()}"
    else:
        assert "--user" not in argv
    assert "8000:8000" in argv and f"{root}/db:/app/db" in argv

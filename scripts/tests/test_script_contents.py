"""Static checks on the deploy scripts (Sprint 9: TC-9.11, 9.22, 9.23, 9.24, 9.36)."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / "scripts"
MAC = ["start_mac.sh", "stop_mac.sh"]
WIN = ["start_windows.ps1", "stop_windows.ps1"]
ALL = MAC + WIN


def _read(name: str) -> str:
    return (SCRIPTS / name).read_text()


def _code(name: str) -> str:
    """Script text with comment-only lines removed."""
    return "\n".join(ln for ln in _read(name).splitlines() if not ln.lstrip().startswith("#"))


def test_TC_9_11_scripts_never_delete_data_and_share_required_tokens():
    for name in ALL:
        text = _read(name)
        for banned in ("docker rm -v", "volume rm", "system prune"):
            assert banned not in text, f"{name} contains {banned!r}"
        assert not re.search(r"rm\s+(-\w*v\w*|--volumes)\b", text), name
        assert not re.search(r"-v\s+trade[\w-]*:", text), f"{name} uses a named volume"
    for name in ("start_mac.sh", "start_windows.ps1"):
        text = _read(name)
        for token in ("8000:8000", "/app/db", "--env-file", "trade-digital-assistant"):
            assert token in text, f"{name} missing {token}"
    assert "--build" in _read("start_mac.sh")
    assert re.search(r"-Build\b", _read("start_windows.ps1"))
    for name in ("stop_mac.sh", "stop_windows.ps1"):
        assert "trade-digital-assistant" in _read(name)


def test_TC_9_22_mac_and_windows_have_same_branches():
    for start, flag in (("start_mac.sh", "--build"), ("start_windows.ps1", "$Build")):
        code = _code(start)
        assert "docker ps -q" in code, f"{start}: running-container check"
        assert "docker ps -a -q" in code, f"{start}: stopped-container check"
        assert "docker stop" in code and "docker rm" in code, start
        assert "docker image inspect" in code, start
        assert "docker build" in code and "docker run" in code, start
        assert flag in code, start
        # replace-on-build: the stop/remove comes after the build and after the flag check
        assert code.index("docker build") < code.index("docker stop") < code.index("docker run")
        # running + no build flag -> exit 0 without a second container, before docker run
        assert re.search(r"exit 0", code), start
        assert code.index("exit 0") < code.index("docker run"), start
    for stop in ("stop_mac.sh", "stop_windows.ps1"):
        code = _code(stop)
        assert "docker ps -a -q" in code, stop
        assert "docker stop" in code and "docker rm" in code, stop
        assert "docker run" not in code and "docker build" not in code, stop
        assert code.index("docker ps -a -q") < code.index("docker stop") < code.index("docker rm")


def test_TC_9_23_no_docker_compose_anywhere():
    for name in ALL:
        assert "docker-compose" not in _read(name), name
    assert "docker-compose" not in (REPO_ROOT / "Dockerfile").read_text()


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="pwsh not installed")
@pytest.mark.parametrize("name", WIN)
def test_TC_9_24_powershell_scripts_parse_without_errors(name):
    path = SCRIPTS / name
    cmd = (
        f"$e=$null; [System.Management.Automation.Language.Parser]::ParseFile('{path}',[ref]$null,[ref]$e) "
        "| Out-Null; if ($e -and $e.Count -gt 0) { $e | ForEach-Object { $_.ToString() }; exit 1 }"
    )
    r = subprocess.run(["pwsh", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def test_TC_9_36_db_created_before_run_and_user_flag_linux_only():
    sh = _code("start_mac.sh")
    run_pos = sh.index("docker run")
    mk = re.search(r'mkdir -p "?\$ROOT/db"?', sh)
    assert mk and mk.start() < run_pos, "mkdir -p db must precede docker run"
    assert "uname" in sh
    assert "--user" in sh and "id -u" in sh and "id -g" in sh
    # --user must sit inside the Linux branch of the uname check
    linux_if = re.search(r'if \[ "\$\(uname -s\)" = "Linux" \]; then(.*?)\nfi', sh, re.S)
    assert linux_if, "uname -s = Linux branch not found"
    assert "--user" in linux_if.group(1)
    assert sh.count("--user") == 1

    ps = _code("start_windows.ps1")
    mk = re.search(r"New-Item[^\n]*\bdb\b|\bmkdir\b[^\n]*\bdb\b", ps)
    assert mk and mk.start() < ps.index("docker run"), "db dir must be created before docker run"
    assert "--user" not in ps

    for name in ALL:
        text = _read(name)
        assert "--user root" not in text and not re.search(r"\s-u\s*0\b", text), name

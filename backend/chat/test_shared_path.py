"""TC-7.44: structural scan - chat/llm hold no validation rule, no table writes outside chat_messages, no mock refs."""
import ast
import re
from pathlib import Path

import trading.validation as validation
from watchlist.service import NOT_FOUND_MESSAGE

BACKEND = Path(__file__).resolve().parent.parent


def source_files(*dirs):
    out = []
    for d in dirs:
        for p in sorted((BACKEND / d).rglob("*.py")):
            if p.name.startswith("test_") or p.name == "conftest.py":
                continue
            out.append(p)
    return out


def test_tc_7_44_shared_path_scan():
    files = source_files("chat", "llm")
    assert {p.name for p in files} >= {"executor.py", "service.py", "client.py", "store.py"}
    text = {p: p.read_text() for p in files}

    # (1) Sprint 3 / Sprint 4 message fragments, derived from the modules themselves so this cannot pass vacuously
    # (fragments are derived, not typed, so this file is not itself a duplicate of the Sprint 3 literals)
    cut = lambda text: text.split(":")[0] + ":"  # noqa: E731
    fragments = {
        validation.ERR_SIDE.split("'")[0],
        validation.ERR_QUANTITY.split(" 0")[0],
        cut(validation.err_unknown_ticker("X")),
        cut(validation.err_insufficient_cash(1.0, 1.0)),
        cut(validation.err_insufficient_shares(1.0, "X", 1.0)),
        NOT_FOUND_MESSAGE.format(ticker="X").split("X")[1],
        NOT_FOUND_MESSAGE.split("{ticker}")[0],
    }
    assert all(len(f) > 4 for f in fragments)
    exposed = [v for k, v in vars(validation).items() if k.startswith("ERR_") and isinstance(v, str)]
    assert exposed, "trading.validation exposes no message constants"
    fragments |= set(exposed)
    assert NOT_FOUND_MESSAGE.split("{ticker}")[0]
    for path, src in text.items():
        for frag in fragments:
            assert frag not in src, f"{frag!r} found in {path.name}"

    # (2) no direct portfolio/watchlist writes
    for stmt in ("INSERT INTO trades", "INSERT INTO positions", "UPDATE positions", "DELETE FROM positions",
                 "UPDATE users_profile", "INSERT INTO portfolio_snapshots", "INSERT INTO watchlist",
                 "DELETE FROM watchlist"):
        for path, src in text.items():
            assert stmt not in src, f"{stmt!r} found in {path.name}"

    # (3) executor imports the shared callables and defines no validator
    tree = ast.parse((BACKEND / "chat" / "executor.py").read_text())
    imported = set()
    attrs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            imported |= {a.asname or a.name for a in node.names}
            imported.add(f"{node.module}")
        elif isinstance(node, ast.Attribute):
            attrs.add(node.attr)
    assert "TradeRejectedError" in imported
    assert "trading" in imported and "watchlist" in imported  # service modules imported by module
    assert {"execute_trade", "add_ticker", "remove_ticker"} <= attrs  # called through the module attribute
    funcs = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert not [f for f in funcs if f.startswith("validate")]

    # (4) only llm/client.py knows about the mock switch
    for path in source_files("chat"):
        src = path.read_text()
        assert "LLM_MOCK" not in src
        assert not re.search("mock", src, re.IGNORECASE), path.name
    others = [p.name for p in source_files("llm") if "LLM_MOCK" in p.read_text()]
    assert others == ["client.py"]

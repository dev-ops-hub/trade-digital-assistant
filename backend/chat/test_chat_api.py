"""TC-7.18 .. TC-7.43, TC-7.45 .. TC-7.48: POST/GET /api/chat end to end (harness H)."""
import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

import litellm
import pytest
from fastapi.testclient import TestClient

from app.main import app
from chat import store
from chat.conftest import SeedingStub, count, cash, db_rows
from chat.constants import (
    EMPTY_MESSAGE_ERROR,
    INTERNAL_ACTION_ERROR,
    MALFORMED_OUTPUT_MESSAGE,
    PERSIST_ERROR_MESSAGE,
    PROVIDER_ERROR_MESSAGE,
)
from db.connection import get_connection
from llm.mock import MOCK_FIXTURES
from trading import service as trading_service
from trading.validation import TradeIntent, TradeRejectedError
from trading.validation import validate_trade as shared_validate
from watchlist import service as watchlist_service
from watchlist.service import WatchlistError

ENVELOPE_KEYS = {"message", "trades_executed", "watchlist_changes_applied", "errors"}


def post(client, text="hello"):
    return client.post("/api/chat", json={"message": text})


def propose(fake, message="x", trades=None, changes=None):
    body = {"message": message}
    if trades is not None:
        body["trades"] = [{"ticker": t, "side": s, "quantity": q} for t, s, q in trades]
    if changes is not None:
        body["watchlist_changes"] = [{"ticker": t, "action": a} for t, a in changes]
    fake.reply(json.dumps(body))


def trade_err(ticker, side, qty, held, cash_balance, price):
    return shared_validate(TradeIntent(ticker, side, qty), held, cash_balance, price)


def manual_trade(client, ticker, side, qty):
    return client.post("/api/portfolio/trade", json={"ticker": ticker, "side": side, "quantity": qty})


def mock_msg(name):
    return json.loads(MOCK_FIXTURES[name])["message"]


def watchlist_count():
    return count("watchlist")


def test_tc_7_18_mock_message_only(client, fake_litellm, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    fake_litellm.fail_if_called = True
    r = post(client, "hello")
    assert r.status_code == 200
    assert r.json() == {"message": mock_msg("message_only"), "trades_executed": [],
                        "watchlist_changes_applied": [], "errors": []}
    assert set(r.json()) == ENVELOPE_KEYS
    assert cash() == 10000.0


def test_tc_7_19_mock_trade(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    r = post(client, "please buy AAPL")
    assert r.status_code == 200
    body = r.json()
    assert body["trades_executed"] == [{"ticker": "AAPL", "side": "buy", "quantity": 10.0, "price": 190.0}]
    assert "executed_at" not in body["trades_executed"][0]
    assert body["errors"] == []
    assert cash() == 8100.0
    pos = db_rows("SELECT ticker, quantity, avg_cost FROM positions")
    assert [(p["ticker"], p["quantity"], p["avg_cost"]) for p in pos] == [("AAPL", 10.0, 190.0)]
    assert count("trades") == 1
    assert count("portfolio_snapshots") == 1


def test_tc_7_20_malformed(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    assert MALFORMED_OUTPUT_MESSAGE == "Sorry, I couldn't process that — try rephrasing"
    r = post(client, "malformed")
    assert r.status_code == 200
    assert r.json() == {"message": MALFORMED_OUTPUT_MESSAGE, "trades_executed": [],
                        "watchlist_changes_applied": [], "errors": []}
    for bad in ("Expecting", "JSONDecodeError", "truncated output", "Traceback"):
        assert bad not in r.text
    assert count("trades") == 0 and count("positions") == 0 and watchlist_count() == 10
    rows = db_rows("SELECT role, content FROM chat_messages ORDER BY created_at, rowid")
    assert [(x["role"], x["content"]) for x in rows] == [("user", "malformed"), ("assistant", MALFORMED_OUTPUT_MESSAGE)]


def test_tc_7_21_watchlist_add_and_repeat(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    for _ in range(2):
        r = post(client, "watchlist")
        assert r.status_code == 200
        assert r.json()["watchlist_changes_applied"] == [{"ticker": "PYPL", "action": "add"}]
        assert r.json()["errors"] == []
        assert len(db_rows("SELECT 1 FROM watchlist WHERE ticker='PYPL'")) == 1


def test_tc_7_22_combination_order(client, monkeypatch, spy):
    monkeypatch.setenv("LLM_MOCK", "true")
    r = post(client, "combination")
    body = r.json()
    assert body["trades_executed"] == [
        {"ticker": "AAPL", "side": "buy", "quantity": 5.0, "price": 190.0},
        {"ticker": "MSFT", "side": "buy", "quantity": 2.0, "price": 400.0},
    ]
    assert body["watchlist_changes_applied"] == [{"ticker": "PYPL", "action": "add"}]
    assert cash() == 10000.0 - 950.0 - 800.0 == 8250.0
    assert [(e[0], e[1][0]) for e in spy.log] == [
        ("add_ticker", "default"), ("execute_trade", "AAPL"), ("execute_trade", "MSFT")]
    assert spy.log[0][1][1] == "PYPL"


def test_tc_7_23_mock_overdraw(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    r = post(client, "overdraw")
    assert r.status_code == 200
    body = r.json()
    assert body["trades_executed"] == []
    assert body["errors"] == [{
        "type": "trade", "ticker": "AAPL", "side": "buy", "quantity": 1000000.0,
        "error": trade_err("AAPL", "buy", 1000000.0, {}, 10000.0, 190.0)}]
    assert body["message"] == mock_msg("overdraw")
    assert cash() == 10000.0
    assert count("trades") == 0 and count("portfolio_snapshots") == 0


def test_tc_7_24_independent_failures(client, fake_litellm):
    propose(fake_litellm, "All done!", trades=[("AAPL", "buy", 5), ("GOOGL", "sell", 3), ("MSFT", "buy", 2)])
    r = post(client)
    assert r.status_code == 200
    body = r.json()
    assert [t["ticker"] for t in body["trades_executed"]] == ["AAPL", "MSFT"]
    assert [t["quantity"] for t in body["trades_executed"]] == [5.0, 2.0]
    assert body["errors"] == [{"type": "trade", "ticker": "GOOGL", "side": "sell", "quantity": 3.0,
                               "error": trade_err("GOOGL", "sell", 3.0, {}, 9050.0, 175.0)}]
    assert cash() == 8250.0
    assert body["message"] == "All done!"
    assert len(fake_litellm.calls) == 1


def test_tc_7_25_schema_invalid_runs_nothing(client, fake_litellm, spy):
    fake_litellm.reply('{"message":"x","trades":[{"ticker":"AAPL","side":"buy"}]}')
    r = post(client)
    assert r.status_code == 200
    assert r.json() == {"message": MALFORMED_OUTPUT_MESSAGE, "trades_executed": [],
                        "watchlist_changes_applied": [], "errors": []}
    assert spy.log == []
    assert len(fake_litellm.calls) == 1
    assert count("chat_messages") == 2


def test_tc_7_26_error_text_matches_manual_and_verbatim(client, fake_litellm, monkeypatch):
    assert manual_trade(client, "AAPL", "buy", 10).status_code == 200
    propose(fake_litellm, trades=[("AAPL", "sell", 15)])
    chat_err = post(client).json()["errors"][0]["error"]
    manual = manual_trade(client, "AAPL", "sell", 15)
    assert manual.status_code == 400
    assert chat_err == manual.json()["error"] == trade_err("AAPL", "sell", 15.0, {"AAPL": 10.0}, 8100.0, 190.0)
    assert db_rows("SELECT quantity FROM positions")[0]["quantity"] == 10.0
    assert count("trades") == 1

    def reject(*args, **kwargs):
        raise TradeRejectedError("x")

    monkeypatch.setattr(trading_service, "execute_trade", reject)
    propose(fake_litellm, trades=[("MSFT", "buy", 1)])
    assert post(client).json()["errors"][0]["error"] == "x"


def test_tc_7_27_unknown_and_overspend_match_manual(client, fake_litellm):
    reqs = [("ZZZZ", 1), ("aapl", 1), ("AAPL", 100000)]
    propose(fake_litellm, trades=[(t, "buy", q) for t, q in reqs])
    body = post(client).json()
    assert body["trades_executed"] == []
    assert len(body["errors"]) == 3
    for err, (t, q) in zip(body["errors"], reqs):
        m = manual_trade(client, t, "buy", q)
        assert m.status_code == 400
        assert err["error"] == m.json()["error"]
    assert cash() == 10000.0 and count("trades") == 0


def test_tc_7_28_value_rules_reach_validate_trade(client, fake_litellm):
    propose(fake_litellm, trades=[("AAPL", "hold", 1), ("AAPL", "buy", 0), ("AAPL", "buy", -5), ("MSFT", "buy", 1)])
    r = post(client)
    assert r.status_code == 200
    body = r.json()
    assert [e["error"] for e in body["errors"]] == [
        trade_err("AAPL", "hold", 1.0, {}, 10000.0, 190.0),
        trade_err("AAPL", "buy", 0.0, {}, 10000.0, 190.0),
        trade_err("AAPL", "buy", -5.0, {}, 10000.0, 190.0),
    ]
    assert [t["ticker"] for t in body["trades_executed"]] == ["MSFT"]


def test_tc_7_29_watchlist_adds_idempotent(client, fake_litellm):
    propose(fake_litellm, changes=[("AAPL", "add"), ("PYPL", "add"), ("PYPL", "add")])
    body = post(client).json()
    assert body["watchlist_changes_applied"] == [{"ticker": t, "action": "add"} for t in ("AAPL", "PYPL", "PYPL")]
    assert body["errors"] == []
    assert watchlist_count() == 11


def test_tc_7_30_watchlist_errors_match_manual(client, fake_litellm):
    propose(fake_litellm, changes=[("ZZZZ", "remove"), ("", "add"), ("AAPL", "remove")])
    body = post(client).json()
    d = client.delete("/api/watchlist/ZZZZ")
    p = client.post("/api/watchlist", json={"ticker": ""})
    assert d.status_code == 404 and p.status_code == 400
    assert body["errors"] == [
        {"type": "watchlist", "ticker": "ZZZZ", "action": "remove", "error": d.json()["error"]},
        {"type": "watchlist", "ticker": "", "action": "add", "error": p.json()["error"]},
    ]
    assert body["watchlist_changes_applied"] == [{"ticker": "AAPL", "action": "remove"}]


def test_tc_7_31_watchlist_error_message_verbatim(client, fake_litellm, monkeypatch):
    real_add = watchlist_service.add_ticker

    async def add(user_id, ticker, *a, **k):
        if ticker == "QQQQ":
            raise WatchlistError("Unknown symbol: QQQQ")
        return await real_add(user_id, ticker, *a, **k)

    monkeypatch.setattr(watchlist_service, "add_ticker", add)
    propose(fake_litellm, changes=[("QQQQ", "add"), ("PYPL", "add")])
    body = post(client).json()
    assert body["errors"] == [{"type": "watchlist", "ticker": "QQQQ", "action": "add", "error": "Unknown symbol: QQQQ"}]
    assert body["watchlist_changes_applied"] == [{"ticker": "PYPL", "action": "add"}]


def test_tc_7_32_unexpected_exception_is_internal_error(client, fake_litellm, monkeypatch):
    real = trading_service.execute_trade

    def trade(ticker, *a, **k):
        if ticker == "MSFT":
            raise RuntimeError("db boom")
        return real(ticker, *a, **k)

    monkeypatch.setattr(trading_service, "execute_trade", trade)
    propose(fake_litellm, trades=[("AAPL", "buy", 1), ("MSFT", "buy", 1), ("TSLA", "buy", 1)])
    r = post(client)
    assert r.status_code == 200
    body = r.json()
    assert [t["ticker"] for t in body["trades_executed"]] == ["AAPL", "TSLA"]
    assert body["errors"] == [{"type": "trade", "ticker": "MSFT", "side": "buy", "quantity": 1.0,
                               "error": INTERNAL_ACTION_ERROR}]
    assert "db boom" not in r.text


def test_tc_7_33_persisted_rows(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    body = post(client, "please buy AAPL").json()
    rows = db_rows("SELECT * FROM chat_messages WHERE user_id='default' ORDER BY created_at, rowid")
    assert len(rows) == 2
    u, a = rows
    assert (u["role"], u["content"], u["actions"]) == ("user", "please buy AAPL", None)
    assert a["role"] == "assistant" and a["content"] == body["message"]
    assert json.loads(a["actions"]) == {"trades_executed": body["trades_executed"],
                                       "watchlist_changes_applied": [], "errors": []}
    assert u["created_at"] <= a["created_at"]
    for r in rows:
        datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))


def test_tc_7_34_committed_before_return(client, db_file, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    seen = []
    real = store.persist_turn

    def wrapper(*args, **kwargs):
        result = real(*args, **kwargs)
        other = sqlite3.connect(db_file)
        seen.append(other.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0])
        other.close()
        return result

    monkeypatch.setattr(store, "persist_turn", wrapper)
    assert post(client, "please buy AAPL").status_code == 200
    assert seen == [2]


def test_tc_7_35_persist_failure_keeps_trades(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr(store, "persist_turn", boom)
    r = post(client, "please buy AAPL")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == ENVELOPE_KEYS
    assert body["trades_executed"] == [{"ticker": "AAPL", "side": "buy", "quantity": 10.0, "price": 190.0}]
    assert body["errors"] == [{"type": "persistence", "error": PERSIST_ERROR_MESSAGE}]
    assert "disk full" not in r.text
    assert count("positions") == 1 and count("trades") == 1
    assert count("chat_messages") == 0
    r2 = post(client, "hello")
    assert r2.status_code == 200
    assert r2.json()["trades_executed"] == [] and r2.json()["watchlist_changes_applied"] == []
    assert r2.json()["errors"] == [{"type": "persistence", "error": PERSIST_ERROR_MESSAGE}]
    g = client.get("/api/chat")
    assert g.status_code == 200 and g.json() == []


def test_tc_7_36_get_history(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    g = client.get("/api/chat")
    assert g.status_code == 200 and g.json() == []
    r1 = post(client, "hello").json()
    r2 = post(client, "please buy AAPL").json()
    msgs = client.get("/api/chat").json()
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]
    for m in msgs:
        assert set(m) == {"id", "role", "content", "actions", "created_at"}
    assert msgs[0]["actions"] is None and msgs[2]["actions"] is None
    assert msgs[3]["actions"] == {
        "trades_executed": [{"ticker": "AAPL", "side": "buy", "quantity": 10.0, "price": 190.0}],
        "watchlist_changes_applied": [], "errors": []}
    assert [m["content"] for m in msgs] == ["hello", r1["message"], "please buy AAPL", r2["message"]]


def test_tc_7_37_created_at_generated_in_persist_turn(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    monkeypatch.setattr(store, "_now_iso", lambda: "2026-10-14T12:00:00+00:00")
    for text in ("malformed", "hello", "please buy AAPL"):
        assert post(client, text).status_code == 200
    msgs = client.get("/api/chat").json()
    assert {m["created_at"] for m in msgs} == {"2026-10-14T12:00:00+00:00"}
    assert [m["role"] for m in msgs] == ["user", "assistant"] * 3
    assert [m["content"] for m in msgs][::2] == ["malformed", "hello", "please buy AAPL"]
    assert msgs[1]["content"] == MALFORMED_OUTPUT_MESSAGE
    assert msgs[1]["actions"] == {"trades_executed": [], "watchlist_changes_applied": [], "errors": []}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"json": {"message": ""}}, {"json": {"message": "   "}}, {"json": {}}, {"json": {"message": 5}},
        {"content": "not json"}, {"content": "[]"}, {"content": '"text"'}, {"content": "null"}, {"content": b""},
    ],
)
def test_tc_7_38_bad_request_body_is_400(client, fake_litellm, kwargs):
    fake_litellm.fail_if_called = True
    if "content" in kwargs:
        kwargs = {**kwargs, "headers": {"content-type": "application/json"}}
    r = client.post("/api/chat", **kwargs)
    assert r.status_code == 400
    assert r.json() == {"error": EMPTY_MESSAGE_ERROR}
    assert count("chat_messages") == 0
    assert fake_litellm.calls == []


@pytest.mark.parametrize("which", ["timeout", "auth"])
def test_tc_7_39_provider_failure_is_502(client, fake_litellm, monkeypatch, which):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-SECRET")
    fake_litellm.exc = (
        litellm.Timeout("t", "m", "openrouter") if which == "timeout"
        else litellm.AuthenticationError("bad key sk-test-SECRET", "openrouter", "m")
    )
    r = post(client)
    assert r.status_code == 502
    assert r.json() == {"error": PROVIDER_ERROR_MESSAGE}
    assert "sk-test-SECRET" not in r.text
    assert count("chat_messages") == 0
    assert cash() == 10000.0 and count("positions") == 0 and watchlist_count() == 10


def test_tc_7_40_single_json_body_no_stream(client, fake_litellm):
    fake_litellm.reply('{"message":"x"}')
    r = post(client)
    assert r.headers["content-type"].startswith("application/json")
    assert r.json()["message"] == "x"
    assert len(fake_litellm.calls) == 1
    assert not fake_litellm.calls[0].get("stream")


def test_tc_7_41_null_and_extra_keys(client, fake_litellm):
    fake_litellm.reply('{"message":"ok","trades":null,"watchlist_changes":[],"extra":1}')
    r = post(client)
    assert r.status_code == 200
    assert r.json() == {"message": "ok", "trades_executed": [], "watchlist_changes_applied": [], "errors": []}
    assert count("chat_messages") == 2


def test_tc_7_42_concurrent_turns(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    codes = []

    def run():
        c = TestClient(app)
        codes.append(c.post("/api/chat", json={"message": "please buy AAPL"}).status_code)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert codes == [200, 200]
    assert cash() == 10000.0 - 2 * 1900.0
    assert db_rows("SELECT quantity FROM positions WHERE ticker='AAPL'")[0]["quantity"] == 20.0
    assert count("trades") == 2
    roles = [r["role"] for r in db_rows("SELECT role FROM chat_messages")]
    assert roles.count("user") == 2 and roles.count("assistant") == 2


def test_tc_7_43_only_shared_functions_are_called(client, fake_litellm, monkeypatch, spy):
    monkeypatch.setenv("LLM_MOCK", "true")
    post(client, "combination")
    monkeypatch.delenv("LLM_MOCK")
    propose(fake_litellm, changes=[("PYPL", "remove")])
    post(client)
    names = [e[0] for e in spy.log]
    assert names == ["add_ticker", "execute_trade", "execute_trade", "remove_ticker"]
    assert spy.log[0][1] == ("default", "PYPL")
    provider = app.state.market_data_provider
    for entry, (ticker, qty) in zip(spy.log[1:3], [("AAPL", 5.0), ("MSFT", 2.0)]):
        assert entry[1] == (ticker, "buy", qty)
        assert entry[2]["provider"] is provider
        assert isinstance(entry[2]["connection"], sqlite3.Connection)
    assert spy.log[3][1] == ("default", "PYPL")


def test_tc_7_45_route_registered_once():
    # include_router nests routes in this FastAPI version, so read the flattened OpenAPI paths
    methods = {m.upper() for m in app.openapi()["paths"].get("/api/chat", {})}
    main = (Path(__file__).resolve().parent.parent / "app" / "main.py").read_text()
    assert main.count("app.include_router(chat_router)") == 1


def test_tc_7_46_add_then_buy_new_ticker(client, fake_litellm, monkeypatch, spy):
    monkeypatch.setattr(app.state, "market_data_provider", SeedingStub())
    fake_litellm.reply(json.dumps({
        "message": "x",
        "trades": [{"ticker": "PYPL", "side": "buy", "quantity": 1}],
        "watchlist_changes": [{"ticker": "PYPL", "action": "add"}],
    }))
    body = post(client).json()
    assert body["watchlist_changes_applied"] == [{"ticker": "PYPL", "action": "add"}]
    assert body["trades_executed"] == [{"ticker": "PYPL", "side": "buy", "quantity": 1.0, "price": 100.0}]
    assert body["errors"] == []
    assert [e[0] for e in spy.log] == ["add_ticker", "execute_trade"]


def test_tc_7_46_plain_stub_buy_fails_with_shared_text(client, fake_litellm):
    fake_litellm.reply(json.dumps({
        "message": "x",
        "trades": [{"ticker": "PYPL", "side": "buy", "quantity": 1}],
        "watchlist_changes": [{"ticker": "PYPL", "action": "add"}],
    }))
    body = post(client).json()
    assert body["watchlist_changes_applied"] == [{"ticker": "PYPL", "action": "add"}]
    assert body["trades_executed"] == []
    manual = manual_trade(client, "PYPL", "buy", 1)
    assert [e["error"] for e in body["errors"]] == [manual.json()["error"]]
    assert body["errors"][0]["type"] == "trade"


def test_tc_7_47_mixed_failures_watchlist_first(client, fake_litellm, spy):
    propose(fake_litellm, trades=[("AAPL", "buy", 1), ("MSFT", "buy", 1)],
            changes=[("", "add"), ("ZZZZ", "remove")])
    r = post(client)
    assert r.status_code == 200
    body = r.json()
    assert [e["type"] for e in body["errors"]] == ["watchlist", "watchlist"]
    assert [t["ticker"] for t in body["trades_executed"]] == ["AAPL", "MSFT"]
    assert [(e[0], e[1][0]) for e in spy.log] == [
        ("add_ticker", "default"), ("remove_ticker", "default"), ("execute_trade", "AAPL"), ("execute_trade", "MSFT")]


def test_tc_7_48_second_insert_fails_rolls_back_user_row(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    conn = get_connection()
    with conn:
        conn.execute(
            "CREATE TRIGGER fail_assistant BEFORE INSERT ON chat_messages WHEN NEW.role = 'assistant' "
            "BEGIN SELECT RAISE(ABORT, 'forced'); END"
        )
    conn.close()
    r = post(client, "please buy AAPL")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == ENVELOPE_KEYS
    assert body["errors"] == [{"type": "persistence", "error": PERSIST_ERROR_MESSAGE}]
    assert count("positions") == 1 and count("trades") == 1
    assert count("chat_messages") == 0
    assert client.get("/api/chat").json() == []

"""TC-3.9, 3.12, 3.16-3.19, 3.32: trade execution via route and execute_trade."""
import pytest

from db.connection import get_connection
from tests.conftest import counts, db_rows
from trading.service import execute_trade
from trading.validation import (
    ERR_QUANTITY,
    ERR_SIDE,
    TradeIntent,
    TradeRejectedError,
    err_insufficient_cash,
    err_insufficient_shares,
    err_unknown_ticker,
    validate_trade,
)


def buy(client, t, q):
    return client.post("/api/portfolio/trade", json={"ticker": t, "quantity": q, "side": "buy"})


def sell(client, t, q):
    return client.post("/api/portfolio/trade", json={"ticker": t, "quantity": q, "side": "sell"})


def test_tc_3_9_buy_applies_everything(client):
    r = buy(client, "AAPL", 10)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"ticker", "side", "quantity", "price", "executed_at"}
    assert (body["ticker"], body["side"], body["quantity"], body["price"]) == ("AAPL", "buy", 10.0, 190.0)
    c = counts()
    assert c["cash"] == 8100.0 and c["positions"] == 1 and c["trades"] == 1 and c["snapshots"] == 1
    pos = db_rows("SELECT quantity, avg_cost, user_id FROM positions")[0]
    assert (pos["quantity"], pos["avg_cost"], pos["user_id"]) == (10.0, 190.0, "default")
    assert db_rows("SELECT total_value FROM portfolio_snapshots")[0]["total_value"] == 10000.0
    t = db_rows("SELECT side, quantity, price FROM trades")[0]
    assert (t["side"], t["quantity"], t["price"]) == ("buy", 10.0, 190.0)


def test_tc_3_12_full_sell_deletes_then_fresh_insert(client, provider):
    buy(client, "AAPL", 10)
    assert sell(client, "AAPL", 10).status_code == 200
    assert db_rows("SELECT COUNT(*) c FROM positions WHERE ticker='AAPL' AND user_id='default'")[0]["c"] == 0
    assert counts()["cash"] == 10000.0
    provider.set("AAPL", 200.0)
    buy(client, "AAPL", 5)
    assert db_rows("SELECT avg_cost FROM positions WHERE ticker='AAPL'")[0]["avg_cost"] == 200.0


def test_tc_3_16_insufficient_cash(client):
    r = buy(client, "TSLA", 50)
    assert r.status_code == 400
    assert r.json() == {"error": err_insufficient_cash(12500.0, 10000.0)}
    assert counts() == {"positions": 0, "trades": 0, "snapshots": 0, "cash": 10000.0}


def test_tc_3_17_oversell(client):
    buy(client, "AAPL", 10)
    before = counts()
    r = sell(client, "AAPL", 15)
    assert r.status_code == 400
    assert r.json() == {"error": err_insufficient_shares(15.0, "AAPL", 10.0)}
    assert counts() == before


def test_tc_3_18_fractional(client):
    assert buy(client, "AAPL", 0.5).status_code == 200
    assert db_rows("SELECT quantity FROM positions")[0]["quantity"] == 0.5
    assert counts()["cash"] == 9905.0
    assert db_rows("SELECT quantity FROM trades")[0]["quantity"] == 0.5


def test_tc_3_19_exact_cash(client):
    assert buy(client, "V", 50).status_code == 200
    assert counts()["cash"] == 0.0


def _conn(db_file):
    return get_connection(db_file)


@pytest.mark.parametrize(
    "ticker,side,qty,state",
    [
        ("AAPL", "sell", 15.0, "held10"),
        ("TSLA", "buy", 50.0, "empty"),
        ("ZZZZ", "buy", 1.0, "empty"),
        ("AAPL", "hold", 1.0, "empty"),
        ("AAPL", "buy", 0.0, "empty"),
    ],
)
def test_tc_3_32_rejections_raise_typed_error(db_file, provider, ticker, side, qty, state):
    conn = _conn(db_file)
    try:
        if state == "held10":
            execute_trade("AAPL", "buy", 10.0, provider=provider, connection=conn)
        before = counts()
        cash = conn.execute("SELECT cash_balance FROM users_profile").fetchone()[0]
        held = {r["ticker"]: r["quantity"] for r in conn.execute("SELECT ticker, quantity FROM positions")}
        q = provider.get_price(ticker)
        expected = validate_trade(TradeIntent(ticker, side, qty), held, cash, q.price if q else None)
        assert expected is not None
        with pytest.raises(TradeRejectedError) as ei:
            execute_trade(ticker, side, qty, provider=provider, connection=conn)
        assert ei.value.message == expected
        assert counts() == before
        assert conn.in_transaction is False
        probe = get_connection(db_file)
        probe.execute("PRAGMA busy_timeout=0")
        try:
            probe.execute("BEGIN IMMEDIATE")
            probe.rollback()
        finally:
            probe.close()
    finally:
        conn.close()


def test_tc_3_32_messages_are_the_shared_constants(db_file, provider):
    conn = _conn(db_file)
    try:
        for args, msg in [
            (("ZZZZ", "buy", 1.0), err_unknown_ticker("ZZZZ")),
            (("AAPL", "hold", 1.0), ERR_SIDE),
            (("AAPL", "buy", 0.0), ERR_QUANTITY),
        ]:
            with pytest.raises(TradeRejectedError) as ei:
                execute_trade(*args, provider=provider, connection=conn)
            assert ei.value.message == msg
    finally:
        conn.close()


def test_float_dust_full_sell_deletes_position(client, provider):
    provider.set("AAPL", 1.0)
    buy(client, "AAPL", 0.1)
    buy(client, "AAPL", 0.2)
    assert sell(client, "AAPL", 0.3).status_code == 200
    assert counts()["positions"] == 0


def test_float_dust_mirror_case_full_sell_of_0_8(client, provider):
    """0.7 + 0.1 == 0.7999999999999999 < 0.8: selling 0.8 must be a full sell."""
    provider.set("AAPL", 1.0)
    buy(client, "AAPL", 0.7)
    buy(client, "AAPL", 0.1)
    assert db_rows("SELECT quantity FROM positions")[0]["quantity"] != 0.8
    assert sell(client, "AAPL", 0.8).status_code == 200
    assert counts()["positions"] == 0


def test_dust_tolerance_does_not_allow_real_oversell(client, provider):
    provider.set("AAPL", 1.0)
    buy(client, "AAPL", 1.0)
    r = sell(client, "AAPL", 1.0 + 1e-6)
    assert r.status_code == 400
    assert r.json()["error"].startswith("Insufficient shares")
    assert counts()["positions"] == 1


def test_validate_trade_dust_boundary():
    assert validate_trade(TradeIntent("A", "sell", 0.8), {"A": 0.7999999999999999}, 0.0, 1.0) is None
    assert validate_trade(TradeIntent("A", "sell", 1.0 + 1e-6), {"A": 1.0}, 0.0, 1.0) is not None


def test_unknown_ticker_echo_is_bounded():
    msg = err_unknown_ticker("X" * 5000)
    assert msg == "Unknown ticker: " + "X" * 32 + "..."
    assert err_unknown_ticker("ZZZZ") == "Unknown ticker: ZZZZ"

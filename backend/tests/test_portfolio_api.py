"""TC-3.13-3.15, 3.27, 3.29-3.31, 3.34: portfolio/trade HTTP behaviour."""
import uuid

import pytest

from db.connection import get_connection
from tests.conftest import counts
from trading.validation import (
    ERR_QUANTITY,
    ERR_SIDE,
    TradeRejectedError,
    err_insufficient_shares,
    err_unknown_ticker,
)

FRESH = {"positions": 0, "trades": 0, "snapshots": 0, "cash": 10000.0}


def post(client, **body):
    return client.post("/api/portfolio/trade", json=body)


def test_tc_3_13_fresh_portfolio(client):
    r = client.get("/api/portfolio")
    assert r.status_code == 200
    assert r.json() == {"cash_balance": 10000.0, "total_value": 10000.0, "positions": []}


def test_tc_3_14_portfolio_after_buy(client, provider):
    post(client, ticker="AAPL", quantity=10, side="buy")
    provider.set("AAPL", 195.0)
    post(client, ticker="TSLA", quantity=1, side="buy")
    r = client.get("/api/portfolio").json()
    assert r["cash_balance"] == 10000.0 - 1900.0 - 250.0
    assert [p["ticker"] for p in r["positions"]] == ["AAPL", "TSLA"]
    a = r["positions"][0]
    assert a == {"ticker": "AAPL", "quantity": 10.0, "avg_cost": 190.0, "current_price": 195.0,
                 "unrealized_pnl": (195.0 - 190.0) * 10.0}
    assert r["total_value"] == r["cash_balance"] + 10 * 195.0 + 250.0


def test_tc_3_15_unknown_ticker(client):
    r = post(client, ticker="ZZZZ", quantity=1, side="buy")
    assert r.status_code == 400
    assert r.json() == {"error": err_unknown_ticker("ZZZZ")}
    assert counts() == FRESH


def test_tc_3_27_position_without_quote_does_not_crash(client):
    conn = get_connection()
    conn.execute(
        "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?,?,?,?,?,?)",
        (str(uuid.uuid4()), "default", "NOQT", 5.0, 10.0, "2026-10-14T00:00:00.000Z"),
    )
    conn.commit()
    conn.close()
    r = client.get("/api/portfolio")
    assert r.status_code == 200
    body = r.json()
    assert body["total_value"] == 10000.0
    assert body["positions"] == [{"ticker": "NOQT", "quantity": 5.0, "avg_cost": 10.0}]


def test_tc_3_29_invalid_side_is_400_not_422(client):
    r = post(client, ticker="AAPL", quantity=1.0, side="hold")
    assert r.status_code == 400
    assert r.json() == {"error": ERR_SIDE}
    assert counts() == FRESH


def test_tc_3_30_zero_quantity_is_400_not_422(client):
    r = post(client, ticker="AAPL", quantity=0, side="buy")
    assert r.status_code == 400
    assert r.json() == {"error": ERR_QUANTITY}
    assert counts() == FRESH


@pytest.mark.parametrize(
    "body",
    [
        {"ticker": "AAPL", "side": "buy"},
        {"ticker": "AAPL", "quantity": "abc", "side": "buy"},
        {"ticker": "AAPL", "quantity": "10", "side": "buy"},  # JSON numbers only (audit F1)
        {"ticker": "AAPL", "quantity": True, "side": "buy"},
        {"ticker": "AAPL", "quantity": None, "side": "buy"},
    ],
)
def test_tc_3_31_missing_or_non_numeric_quantity(client, body):
    r = client.post("/api/portfolio/trade", json=body)
    assert r.status_code == 400
    assert r.json() == {"error": ERR_QUANTITY}
    assert counts() == FRESH


def test_tc_3_31_nan_quantity(client):
    r = client.post(
        "/api/portfolio/trade",
        content='{"ticker":"AAPL","quantity":NaN,"side":"buy"}',
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 400
    assert r.json() == {"error": ERR_QUANTITY}


def test_malformed_json_body_is_400(client):
    r = client.post("/api/portfolio/trade", content="not json", headers={"content-type": "application/json"})
    assert r.status_code == 400
    assert set(r.json()) == {"error"}


def test_tc_3_34_route_maps_typed_error(client, monkeypatch):
    r = post(client, ticker="AAPL", quantity=1, side="sell")
    assert r.status_code == 400
    assert r.json() == {"error": err_insufficient_shares(1.0, "AAPL", 0.0)}
    r = post(client, ticker="ZZZZ", quantity=1, side="buy")
    assert r.json() == {"error": err_unknown_ticker("ZZZZ")}

    import portfolio.routes as routes

    def boom(*a, **k):
        raise TradeRejectedError("x")

    monkeypatch.setattr(routes, "execute_trade", boom)
    r = post(client, ticker="AAPL", quantity=1, side="buy")
    assert (r.status_code, r.json()) == (400, {"error": "x"})

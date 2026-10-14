"""TC-3.10, TC-3.11: weighted average cost."""
import pytest

from tests.conftest import db_rows


def _t(client, side, t, q):
    r = client.post("/api/portfolio/trade", json={"ticker": t, "quantity": q, "side": side})
    assert r.status_code == 200, r.text


def _avg():
    return db_rows("SELECT quantity, avg_cost FROM positions WHERE ticker='AAPL'")[0]


def test_tc_3_10_weighted_average(client, provider):
    _t(client, "buy", "AAPL", 10)
    provider.set("AAPL", 210.0)
    _t(client, "buy", "AAPL", 10)
    row = _avg()
    assert row["avg_cost"] == (190.0 * 10 + 210.0 * 10) / 20 == 200.0
    assert row["quantity"] == 20.0


def test_tc_3_11_sell_keeps_avg_cost(client, provider):
    provider.set("AAPL", 100.0)
    _t(client, "buy", "AAPL", 4)
    provider.set("AAPL", 200.0)
    _t(client, "buy", "AAPL", 4)
    assert _avg()["avg_cost"] == 150.0
    provider.set("AAPL", 180.0)
    _t(client, "sell", "AAPL", 3)
    assert _avg()["avg_cost"] == 150.0
    provider.set("AAPL", 200.0)
    _t(client, "buy", "AAPL", 1)
    row = _avg()
    assert row["quantity"] == 6.0
    assert row["avg_cost"] == pytest.approx((150.0 * 5 + 200.0) / 6)

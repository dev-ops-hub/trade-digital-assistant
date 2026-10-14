"""TC-4.7, 4.7a, 4.9, 4.17, 4.23-4.29: watchlist HTTP routes."""
from __future__ import annotations

import pytest

from market_data import PriceQuote
from watchlist import service
from watchlist.conftest import add_row, rows
from watchlist.service import NOT_FOUND_MESSAGE, WatchlistNotFoundError


def test_tc_4_7_massive_unresolved_400(db_file, massive, http, make_client):
    http.responder = lambda u, p: (404, None)
    r = make_client(massive).post("/api/watchlist", json={"ticker": "ZZZZZNOTREAL"})
    assert r.status_code == 400 and list(r.json()) == ["error"]
    assert rows("SELECT 1 FROM watchlist") == []


def test_tc_4_7a_massive_rate_limited_lookup_400(db_file, massive, http, make_client):
    http.responder = lambda u, p: (429, None)
    r = make_client(massive).post("/api/watchlist", json={"ticker": "AAPL"})
    assert r.status_code == 400 and list(r.json()) == ["error"]
    assert rows("SELECT 1 FROM watchlist") == []


def test_post_non_string_and_bad_body_400(db_file, sim, make_client):
    c = make_client(sim)
    assert c.post("/api/watchlist", json={"ticker": 5}).status_code == 400
    assert c.post("/api/watchlist", content=b"not json").status_code == 400


def test_post_add_then_duplicate_200(db_file, sim, make_client):
    c = make_client(sim)
    assert c.post("/api/watchlist", json={"ticker": "PYPL"}).json() == {"ticker": "PYPL", "status": "added"}
    assert c.post("/api/watchlist", json={"ticker": "PYPL"}).json() == {"ticker": "PYPL", "status": "already_present"}


def test_tc_4_9_and_4_29_delete_404_matches_exception(db_file, sim, make_client):
    r = make_client(sim).delete("/api/watchlist/NOTONLIST")
    assert r.status_code == 404
    assert r.json() == {"error": "Ticker 'NOTONLIST' not found on watchlist"}
    assert r.json()["error"] == NOT_FOUND_MESSAGE.format(ticker="NOTONLIST")
    import asyncio

    with pytest.raises(WatchlistNotFoundError) as ei:
        asyncio.run(service.remove_ticker("default", "NOTONLIST"))
    assert r.json() == {"error": ei.value.message}


def test_tc_4_17_delete_untracks(db_file, sim, make_client):
    add_row("AAPL")
    sim.track("AAPL")
    r = make_client(sim).delete("/api/watchlist/AAPL")
    assert r.status_code == 200 and r.json() == {"ticker": "AAPL", "status": "removed"}
    assert rows("SELECT 1 FROM watchlist") == []
    assert "AAPL" not in sim.tracked_tickers()


def test_tc_4_23_order(db_file, sim, make_client):
    add_row("MSFT", "2026-10-14T00:00:00+00:00")
    add_row("GOOGL", "2026-10-14T01:00:00+00:00")
    add_row("AAPL", "2026-10-14T01:00:00+00:00")
    r = make_client(sim).get("/api/watchlist")
    assert r.status_code == 200
    assert [e["ticker"] for e in r.json()] == ["MSFT", "AAPL", "GOOGL"]


def test_tc_4_24_and_4_25_quote_fields(db_file, sim, cache, make_client):
    add_row("AAPL")
    add_row("NEWCO")
    cache.set("AAPL", PriceQuote("AAPL", 191.0, 190.0, "2026-10-14T00:00:00Z", "up"))
    body = {e["ticker"]: e for e in make_client(sim).get("/api/watchlist").json()}
    assert set(body["AAPL"]) == {"ticker", "price", "previous_price", "timestamp", "change_direction"}
    assert body["AAPL"]["price"] == 191.0 and body["AAPL"]["change_direction"] == "up"
    assert body["NEWCO"] == {
        "ticker": "NEWCO", "price": None, "previous_price": None, "timestamp": None, "change_direction": None,
    }


def test_tc_4_26_position_only_not_listed_and_read_only(db_file, sim, cache, make_client):
    add_row("TSLA", table="positions")
    tracked, cached = sim.tracked_tickers(), cache.get_all()
    r = make_client(sim).get("/api/watchlist")
    assert r.json() == []
    assert rows("SELECT 1 FROM watchlist") == []
    assert sim.tracked_tickers() == tracked and cache.get_all() == cached


def test_tc_4_27_empty(db_file, sim, make_client):
    r = make_client(sim).get("/api/watchlist")
    assert r.status_code == 200 and r.json() == []


def test_tc_4_28_removed_ticker_disappears(db_file, sim, make_client):
    add_row("AAPL")
    c = make_client(sim)
    c.delete("/api/watchlist/AAPL")
    assert c.get("/api/watchlist").json() == []


def test_remove_keeps_position_and_portfolio_total(db_file, sim, cache, make_client):
    add_row("AAPL")
    add_row("AAPL", table="positions")
    cache.set("AAPL", PriceQuote("AAPL", 100.0, 100.0, "t", "flat"))
    c = make_client(sim)
    before = c.get("/api/portfolio").json()
    assert c.delete("/api/watchlist/AAPL").status_code == 200
    assert c.get("/api/portfolio").json() == before

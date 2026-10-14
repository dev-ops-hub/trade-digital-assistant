"""TC-2.21: fresh DB + lifespan startup -> all 10 tickers have non-None PriceQuotes."""
from __future__ import annotations

import os
import tempfile

import pytest

from app.main import app
from market_data.cache import PriceCache

DEFAULT_TICKERS = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"}


@pytest.mark.asyncio
async def test_fresh_db_startup_seeds_all_ten_tickers(monkeypatch):
    """TC-2.21: with no MASSIVE_API_KEY set, running the app's startup
    lifespan against a fresh DB results in all ten default tickers having
    non-None PriceQuotes, with no manual migration step."""
    tmpdir = tempfile.mkdtemp()
    db_path = os.path.join(tmpdir, "fresh.db")
    monkeypatch.setenv("DB_PATH", db_path)
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)

    import db.connection as connection_module

    monkeypatch.setattr(connection_module, "DB_PATH", db_path)

    PriceCache._reset()
    try:
        async with app.router.lifespan_context(app):
            provider = app.state.market_data_provider
            for ticker in DEFAULT_TICKERS:
                quote = provider.get_price(ticker)
                assert quote is not None, f"expected a seeded quote for {ticker}"
    finally:
        PriceCache._reset()

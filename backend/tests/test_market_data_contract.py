"""TC-1.15, TC-1.16, TC-1.17, TC-1.21: Market data interface contract tests."""
import subprocess
import sys
from pathlib import Path

from market_data import ChangeDirection, MarketDataProvider, PriceQuote
from market_data.cache import PriceCache


class TestPriceQuote:
    def test_price_quote_construction(self):
        """TC-1.15: PriceQuote has all 5 fields and is frozen."""
        quote = PriceQuote(
            ticker="AAPL",
            price=190.0,
            previous_price=189.5,
            timestamp="2026-01-01T00:00:00Z",
            change_direction="up",
        )
        assert quote.ticker == "AAPL"
        assert quote.price == 190.0
        assert quote.previous_price == 189.5
        assert quote.timestamp == "2026-01-01T00:00:00Z"
        assert quote.change_direction == "up"

        # Verify immutability
        import pytest
        with pytest.raises(AttributeError):
            quote.price = 200.0  # type: ignore[misc]


class TestPriceCache:
    def setup_method(self):
        PriceCache._reset()

    def test_get_set(self):
        """TC-1.16: PriceCache set/get round-trip and missing ticker returns None."""
        cache = PriceCache()
        quote = PriceQuote(
            ticker="AAPL",
            price=190.0,
            previous_price=189.5,
            timestamp="2026-01-01T00:00:00Z",
            change_direction="up",
        )
        cache.set("AAPL", quote)
        assert cache.get("AAPL") == quote
        assert cache.get("MSFT") is None

    def test_get_all(self):
        cache = PriceCache()
        quote1 = PriceQuote("AAPL", 190.0, 189.5, "2026-01-01T00:00:00Z", "up")
        quote2 = PriceQuote("MSFT", 400.0, 399.0, "2026-01-01T00:00:01Z", "up")
        cache.set("AAPL", quote1)
        cache.set("MSFT", quote2)
        all_quotes = cache.get_all()
        assert len(all_quotes) == 2
        assert all_quotes["AAPL"] == quote1
        assert all_quotes["MSFT"] == quote2

    def test_tickers(self):
        cache = PriceCache()
        assert cache.tickers() == set()
        cache.set("AAPL", PriceQuote("AAPL", 190.0, 189.5, "t", "up"))
        assert cache.tickers() == {"AAPL"}


class TestMarketDataContract:
    def test_arbitrary_ticker_accepted(self):
        """TC-1.17: Track/get_price accept arbitrary ticker strings."""
        # Sprint 4: the placeholder stub is gone; use the real Massive provider.
        from market_data.cache import PriceCache
        from market_data.massive.client import MassiveMarketDataProvider

        provider = MassiveMarketDataProvider(api_key="x", tier="free", cache=PriceCache())
        # These should not raise
        provider.track("ZZZZ-nonstandard")
        provider.track("123")
        provider.track("")
        provider.get_price("ZZZZ-nonstandard")

    def test_no_gbm_or_massive_code(self):
        """TC-1.21 (Sprint 2 scope note): as of Sprint 2, GBM math is
        intentionally implemented in backend/market_data/simulator/** (a
        separate directory this test does not scan). This test's remaining
        purpose is narrower than its Sprint-1 framing: factory.py itself
        (the no-key/with-key *selection* logic) must stay a thin dispatcher
        with no inline GBM/correlation math or direct HTTP client calls —
        only an import of, and return from, the concrete provider classes.
        __init__.py and cache.py (the Protocol/cache contracts) must also
        stay free of such implementation detail.
        """
        market_data_dir = Path(__file__).parents[1] / "market_data"
        # Search for prohibited patterns
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                r"""
import re, sys
text = sys.stdin.read()
patterns = [r'\bgbm\b', r'\bgeometric\b', r'\bbrownian\b', r'\bcorrelat', r'massive.*poll', r'requests\.get', r'httpx\.']
for p in patterns:
    if re.search(p, text, re.IGNORECASE):
        print(f'FOUND: {p}')
        sys.exit(1)
print('OK')
""",
            ],
            input=(market_data_dir / "__init__.py").read_text()
            + "\n"
            + (market_data_dir / "cache.py").read_text()
            + "\n"
            + (market_data_dir / "factory.py").read_text(),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"Found prohibited patterns: {result.stdout}"

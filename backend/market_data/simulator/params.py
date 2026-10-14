from __future__ import annotations

from dataclasses import dataclass

SECTOR_GROUPS: dict[str, frozenset[str]] = {
    "tech": frozenset({"AAPL", "GOOGL", "MSFT", "AMZN", "META", "NVDA"}),
    "finance": frozenset({"JPM", "V"}),
    "auto": frozenset({"TSLA"}),
    "media": frozenset({"NFLX"}),
}


@dataclass(frozen=True)
class TickerParams:
    seed_price: float
    drift: float  # annualized mu
    volatility: float  # annualized sigma


DEFAULT_PARAMS: dict[str, TickerParams] = {
    "AAPL": TickerParams(seed_price=190.0, drift=0.08, volatility=0.25),
    "GOOGL": TickerParams(seed_price=165.0, drift=0.08, volatility=0.26),
    "MSFT": TickerParams(seed_price=420.0, drift=0.08, volatility=0.22),
    "AMZN": TickerParams(seed_price=180.0, drift=0.10, volatility=0.30),
    "META": TickerParams(seed_price=490.0, drift=0.10, volatility=0.32),
    "NVDA": TickerParams(seed_price=120.0, drift=0.15, volatility=0.45),
    "JPM": TickerParams(seed_price=200.0, drift=0.06, volatility=0.20),
    "V": TickerParams(seed_price=280.0, drift=0.06, volatility=0.18),
    "TSLA": TickerParams(seed_price=250.0, drift=0.05, volatility=0.55),
    "NFLX": TickerParams(seed_price=650.0, drift=0.09, volatility=0.35),
}

# Default params assigned to a ticker tracked via track() with no curated
# DEFAULT_PARAMS entry (D5). The seed price itself is randomized per-ticker
# in [50, 300] by the provider; drift/volatility here are fixed defaults.
UNCURATED_DRIFT: float = 0.08
UNCURATED_VOLATILITY: float = 0.30

__all__ = [
    "SECTOR_GROUPS",
    "TickerParams",
    "DEFAULT_PARAMS",
    "UNCURATED_DRIFT",
    "UNCURATED_VOLATILITY",
]

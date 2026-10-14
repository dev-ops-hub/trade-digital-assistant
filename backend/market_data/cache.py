from __future__ import annotations

import threading
from typing import ClassVar

from market_data import PriceQuote


class PriceCache:
    """One shared instance per process.

    Exactly one writer (the active MarketDataProvider's background task);
    any number of readers (SSE handlers, REST handlers).
    """

    _instance: ClassVar[PriceCache | None] = None
    _lock: ClassVar[threading.Lock] = threading.Lock()

    def __new__(cls) -> PriceCache:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._data: dict[str, PriceQuote] = {}
                    cls._instance._data_lock = threading.Lock()
        return cls._instance

    def __init__(self) -> None:
        # __new__ handles initialization; avoid re-initialization
        if not hasattr(self, "_data"):
            self._data: dict[str, PriceQuote] = {}
            self._data_lock = threading.Lock()

    def get(self, ticker: str) -> PriceQuote | None:
        with self._data_lock:
            return self._data.get(ticker)

    def get_all(self) -> dict[str, PriceQuote]:
        with self._data_lock:
            return dict(self._data)

    def set(self, ticker: str, quote: PriceQuote) -> None:
        with self._data_lock:
            self._data[ticker] = quote

    def tickers(self) -> set[str]:
        with self._data_lock:
            return set(self._data.keys())

    @classmethod
    def _reset(cls) -> None:
        """Reset the singleton for testing. Not for production use."""
        with cls._lock:
            cls._instance = None

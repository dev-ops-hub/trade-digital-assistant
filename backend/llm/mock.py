"""Canned structured outputs for deterministic tests (selected by keyword, FR-7.23)."""
from __future__ import annotations

MOCK_FIXTURES: dict[str, str] = {
    "message_only": '{"message": "Mock response: I can analyze your portfolio, suggest trades, and manage your watchlist."}',
    "trades": (
        '{"message": "Mock response: buying 10 shares of AAPL for you.", '
        '"trades": [{"ticker": "AAPL", "side": "buy", "quantity": 10}]}'
    ),
    "watchlist_changes": (
        '{"message": "Mock response: adding PYPL to your watchlist.", '
        '"watchlist_changes": [{"ticker": "PYPL", "action": "add"}]}'
    ),
    "combination": (
        '{"message": "Mock response: buying AAPL and MSFT and adding PYPL.", '
        '"trades": [{"ticker": "AAPL", "side": "buy", "quantity": 5}, {"ticker": "MSFT", "side": "buy", "quantity": 2}], '
        '"watchlist_changes": [{"ticker": "PYPL", "action": "add"}]}'
    ),
    "malformed": '{"message": "Mock response: truncated output", "trades": [',
    "overdraw": (
        '{"message": "Mock response: buying 1000000 shares of AAPL.", '
        '"trades": [{"ticker": "AAPL", "side": "buy", "quantity": 1000000}]}'
    ),
}

# First match wins.
_PRIORITY: list[tuple[str, str]] = [
    ("malformed", "malformed"),
    ("overdraw", "overdraw"),
    ("combination", "combination"),
    ("watchlist", "watchlist_changes"),
    ("buy", "trades"),
]


def select_mock_fixture(user_message: str) -> str:
    text = user_message.lower()
    for keyword, name in _PRIORITY:
        if keyword in text:
            return MOCK_FIXTURES[name]
    return MOCK_FIXTURES["message_only"]

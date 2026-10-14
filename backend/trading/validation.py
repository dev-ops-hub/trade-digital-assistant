"""The ONE shared trade-validation module (Constitution Principle II).

Every trade, whether from the manual trade bar or (Sprint 7) the AI chat
executor, is validated by `validate_trade` via `execute_trade`. All user-facing
error text lives here and nowhere else in non-test source.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ERR_SIDE = "Side must be 'buy' or 'sell'"
ERR_QUANTITY = "Quantity must be greater than 0"


MAX_TICKER_ECHO = 32
# Held/sold quantities within this many shares count as equal (float dust, FR-3.10).
QUANTITY_EPSILON = 1e-9


def err_unknown_ticker(ticker: str) -> str:
    shown = ticker if len(ticker) <= MAX_TICKER_ECHO else ticker[:MAX_TICKER_ECHO] + "..."
    return f"Unknown ticker: {shown}"


def err_insufficient_cash(cost: float, cash_balance: float) -> str:
    return f"Insufficient cash: requires ${cost:,.2f}, have ${cash_balance:,.2f}"


def err_insufficient_shares(quantity: float, ticker: str, held: float) -> str:
    return f"Insufficient shares: cannot sell {float(quantity)} of {ticker}, only {float(held)} held"


class TradeRejectedError(Exception):
    """A trade failed `validate_trade`. `.message` is the exact validation string."""

    message: str

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass(frozen=True)
class TradeIntent:
    ticker: str
    side: Literal["buy", "sell"]
    quantity: float


def validate_trade(
    intent: TradeIntent,
    positions: dict[str, float],
    cash_balance: float,
    fill_price: float | None,
) -> str | None:
    """Return None if valid, else the exact error message. Pure: no DB/cache access."""
    if intent.side not in ("buy", "sell"):
        return ERR_SIDE
    if not intent.quantity > 0:
        return ERR_QUANTITY
    if fill_price is None:
        return err_unknown_ticker(intent.ticker)
    if intent.side == "buy":
        cost = intent.quantity * fill_price
        if cost > cash_balance:
            return err_insufficient_cash(cost, cash_balance)
        return None
    held = positions.get(intent.ticker, 0.0)
    if intent.quantity > held + QUANTITY_EPSILON:  # tolerate float dust in both directions
        return err_insufficient_shares(intent.quantity, intent.ticker, held)
    return None


__all__ = [
    "ERR_QUANTITY",
    "ERR_SIDE",
    "TradeIntent",
    "TradeRejectedError",
    "err_insufficient_cash",
    "err_insufficient_shares",
    "err_unknown_ticker",
    "validate_trade",
]

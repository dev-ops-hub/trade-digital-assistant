"""Structured-output schema the model must produce, and the strict parser (FR-7.16)."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any, Literal

LLM_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "message": {"type": "string"},
        "trades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string"},
                    "side": {"type": "string", "enum": ["buy", "sell"]},
                    "quantity": {"type": "number"},
                },
                "required": ["ticker", "side", "quantity"],
                "additionalProperties": False,
            },
        },
        "watchlist_changes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string"},
                    "action": {"type": "string", "enum": ["add", "remove"]},
                },
                "required": ["ticker", "action"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["message"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class TradeProposal:
    ticker: str
    side: str  # not narrowed here: the shared validator owns the side rule
    quantity: float


@dataclass(frozen=True)
class WatchlistChange:
    ticker: str
    action: Literal["add", "remove"]


@dataclass(frozen=True)
class LLMOutput:
    message: str
    trades: list[TradeProposal]
    watchlist_changes: list[WatchlistChange]


class LLMOutputError(Exception):
    """Malformed JSON or schema-invalid output. `.reason` is for the server log only."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _items(data: dict, key: str) -> list:
    value = data.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        raise LLMOutputError(f"{key} is not a list")
    return value


def parse_llm_output(raw: str) -> LLMOutput:
    """Strict parse: no repair, no fence stripping, no retry."""
    if not isinstance(raw, str):
        raise LLMOutputError("output is not text")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise LLMOutputError(f"invalid JSON: {exc}") from None
    if not isinstance(data, dict):
        raise LLMOutputError("output is not a JSON object")
    message = data.get("message")
    if not isinstance(message, str):
        raise LLMOutputError("message missing or not a string")

    trades: list[TradeProposal] = []
    for item in _items(data, "trades"):
        if not isinstance(item, dict):
            raise LLMOutputError("trade is not an object")
        ticker, side, quantity = item.get("ticker"), item.get("side"), item.get("quantity")
        if not isinstance(ticker, str) or not isinstance(side, str) or not _is_number(quantity):
            raise LLMOutputError("trade has missing or wrongly typed fields")
        try:
            qty = float(quantity)
        except OverflowError:
            raise LLMOutputError("trade quantity out of range") from None
        if not math.isfinite(qty):
            raise LLMOutputError("trade quantity is not finite")
        trades.append(TradeProposal(ticker, side, qty))

    changes: list[WatchlistChange] = []
    for item in _items(data, "watchlist_changes"):
        if not isinstance(item, dict):
            raise LLMOutputError("watchlist change is not an object")
        ticker, action = item.get("ticker"), item.get("action")
        if not isinstance(ticker, str) or action not in ("add", "remove"):
            raise LLMOutputError("watchlist change has missing or invalid fields")
        changes.append(WatchlistChange(ticker, action))

    return LLMOutput(message=message, trades=trades, watchlist_changes=changes)

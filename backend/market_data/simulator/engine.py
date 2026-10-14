from __future__ import annotations

import random
from math import exp, sqrt

from market_data.simulator.params import TickerParams

PRICE_FLOOR: float = 0.01  # D2 — one cent clamp, matches schema's REAL price columns


def step_price(
    current_price: float,
    params: TickerParams,
    dt: float,
    sector_shock: float,
    idiosyncratic_shock: float,
    correlation: float = 0.6,
) -> float:
    """One GBM step with a sector-correlated and idiosyncratic shock component.

    z = sqrt(correlation) * sector_shock + sqrt(1 - correlation) * idiosyncratic_shock
    raw = current_price * exp((drift - 0.5*vol**2)*dt + vol*sqrt(dt)*z)
    Result is floored at PRICE_FLOOR so it is never non-positive (FR-2.16, NFR-2.2).
    """
    z = sqrt(correlation) * sector_shock + sqrt(1 - correlation) * idiosyncratic_shock
    raw = current_price * exp(
        (params.drift - 0.5 * params.volatility**2) * dt + params.volatility * sqrt(dt) * z
    )
    return max(raw, PRICE_FLOOR)


def maybe_event_jump(price: float, jump_probability: float = 0.02) -> float:
    """With probability `jump_probability`, apply a 2-5% jump (random sign).

    Otherwise returns `price` unchanged. Result is floored at PRICE_FLOOR.
    """
    if random.random() < jump_probability:
        magnitude = random.uniform(0.02, 0.05)
        sign = random.choice((-1, 1))
        jumped = price * (1 + sign * magnitude)
        return max(jumped, PRICE_FLOOR)
    return price


__all__ = ["PRICE_FLOOR", "step_price", "maybe_event_jump"]

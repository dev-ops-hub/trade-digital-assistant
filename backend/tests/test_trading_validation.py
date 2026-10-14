"""TC-3.1 .. TC-3.7: pure validate_trade rules (the unit tests may spell literals)."""
from trading.validation import (
    ERR_QUANTITY,
    ERR_SIDE,
    TradeIntent,
    validate_trade,
)


def test_tc_3_1_unknown_ticker():
    assert validate_trade(TradeIntent("ZZZZ", "buy", 1.0), {}, 10000.0, None) == "Unknown ticker: ZZZZ"


def test_tc_3_2_oversell():
    r = validate_trade(TradeIntent("AAPL", "sell", 15.0), {"AAPL": 10.0}, 10000.0, 190.0)
    assert r == "Insufficient shares: cannot sell 15.0 of AAPL, only 10.0 held"


def test_tc_3_3_insufficient_cash_matches_idea_exemplar():
    r = validate_trade(TradeIntent("TSLA", "buy", 50.0), {}, 3200.0, 250.0)
    assert r == "Insufficient cash: requires $12,500.00, have $3,200.00"


def test_tc_3_4_exact_cash_is_valid():
    assert validate_trade(TradeIntent("V", "buy", 50.0), {}, 10000.0, 200.0) is None


def test_tc_3_5_non_positive_quantity():
    for q in (0.0, -5.0):
        assert validate_trade(TradeIntent("AAPL", "buy", q), {}, 10000.0, 190.0) == ERR_QUANTITY
    assert ERR_QUANTITY == "Quantity must be greater than 0"


def test_tc_3_5b_nan_quantity_rejected():
    assert validate_trade(TradeIntent("AAPL", "buy", float("nan")), {}, 10000.0, 190.0) == ERR_QUANTITY


def test_tc_3_6_invalid_side():
    assert validate_trade(TradeIntent("AAPL", "hold", 1.0), {}, 10000.0, 190.0) == ERR_SIDE  # type: ignore[arg-type]
    assert ERR_SIDE == "Side must be 'buy' or 'sell'"


def test_tc_3_7_sell_without_position():
    r = validate_trade(TradeIntent("PYPL", "sell", 5.0), {}, 10000.0, 80.0)
    assert r == "Insufficient shares: cannot sell 5.0 of PYPL, only 0.0 held"

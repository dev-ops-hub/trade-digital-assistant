"""TC-7.10, TC-7.11: mock fixture selection and shape."""
import pytest

from llm.mock import MOCK_FIXTURES, select_mock_fixture
from llm.schema import LLMOutputError, TradeProposal, WatchlistChange, parse_llm_output


def test_tc_7_10_selection_priority():
    cases = {
        "hello": "message_only",
        "please buy AAPL": "trades",
        "update my watchlist": "watchlist_changes",
        "combination": "combination",
        "overdraw": "overdraw",
        "malformed": "malformed",
        "MALFORMED overdraw buy watchlist": "malformed",
        "buy something for my watchlist": "watchlist_changes",
    }
    assert set(MOCK_FIXTURES) == {"message_only", "trades", "watchlist_changes", "combination", "malformed", "overdraw"}
    for message, name in cases.items():
        assert select_mock_fixture(message) == MOCK_FIXTURES[name], message


def test_tc_7_11_fixtures_parse_as_documented():
    m = parse_llm_output(MOCK_FIXTURES["message_only"])
    assert (m.trades, m.watchlist_changes) == ([], [])
    t = parse_llm_output(MOCK_FIXTURES["trades"])
    assert t.trades == [TradeProposal("AAPL", "buy", 10.0)] and t.watchlist_changes == []
    w = parse_llm_output(MOCK_FIXTURES["watchlist_changes"])
    assert w.trades == [] and w.watchlist_changes == [WatchlistChange("PYPL", "add")]
    c = parse_llm_output(MOCK_FIXTURES["combination"])
    assert c.trades == [TradeProposal("AAPL", "buy", 5.0), TradeProposal("MSFT", "buy", 2.0)]
    assert c.watchlist_changes == [WatchlistChange("PYPL", "add")]
    o = parse_llm_output(MOCK_FIXTURES["overdraw"])
    assert o.trades == [TradeProposal("AAPL", "buy", 1000000.0)]
    with pytest.raises(LLMOutputError):
        parse_llm_output(MOCK_FIXTURES["malformed"])

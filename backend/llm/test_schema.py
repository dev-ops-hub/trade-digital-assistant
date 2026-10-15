"""TC-7.1 .. TC-7.6: strict parsing of the LLM structured output (FR-7.16)."""
import pytest

from llm.schema import LLMOutput, LLMOutputError, TradeProposal, WatchlistChange, parse_llm_output


def test_tc_7_1_message_only_defaults_empty_lists():
    assert parse_llm_output('{"message": "hi"}') == LLMOutput(message="hi", trades=[], watchlist_changes=[])


def test_tc_7_2_full_output_parses_into_dataclasses():
    out = parse_llm_output(
        '{"message":"m","trades":[{"ticker":"AAPL","side":"buy","quantity":10}],'
        '"watchlist_changes":[{"ticker":"PYPL","action":"add"}]}'
    )
    assert out.message == "m"
    assert out.trades == [TradeProposal("AAPL", "buy", 10.0)]
    assert isinstance(out.trades[0].quantity, float)
    assert out.watchlist_changes == [WatchlistChange("PYPL", "add")]


FENCED = '```json\n{"message": "x"}\n```'


@pytest.mark.parametrize(
    "raw", ["", "not json", '{"message": "x", "trades": [', "[]", '"text"', "null", FENCED]
)
def test_tc_7_3_malformed_json_raises(raw):
    with pytest.raises(LLMOutputError):
        parse_llm_output(raw)


@pytest.mark.parametrize(
    "raw",
    [
        "{}",
        '{"message": 5}',
        '{"message":"x","trades":"AAPL"}',
        '{"message":"x","trades":[{"ticker":"AAPL","side":"buy"}]}',
        '{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":"ten"}]}',
        '{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":true}]}',
        '{"message":"x","watchlist_changes":[{"ticker":"PYPL","action":"toggle"}]}',
        '{"message":"x","watchlist_changes":[{"ticker":"PYPL","action":"ADD"}]}',
        '{"message":"x","watchlist_changes":[{"action":"add"}]}',
    ],
)
def test_tc_7_4_schema_invalid_raises(raw):
    with pytest.raises(LLMOutputError):
        parse_llm_output(raw)


def test_tc_7_5_value_rules_are_left_to_validate_trade():
    hold = parse_llm_output('{"message":"x","trades":[{"ticker":"AAPL","side":"hold","quantity":0}]}')
    assert hold.trades == [TradeProposal("AAPL", "hold", 0.0)]
    neg = parse_llm_output('{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":-5}]}')
    assert neg.trades == [TradeProposal("AAPL", "buy", -5.0)]
    empty = parse_llm_output('{"message":"","trades":null,"watchlist_changes":[],"extra":1}')
    assert empty == LLMOutput(message="", trades=[], watchlist_changes=[])


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_tc_7_6_non_finite_quantity_raises(token):
    raw = '{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":%s}]}' % token
    with pytest.raises(LLMOutputError):
        parse_llm_output(raw)

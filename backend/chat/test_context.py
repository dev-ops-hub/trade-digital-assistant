"""TC-7.13 .. TC-7.17: what the LLM is sent (context, history, system prompt)."""
import json

from chat.conftest import PRICES, SEEDED, insert_chat_row

PREFIX = "Current portfolio context (JSON): "


def sent_messages(fake):
    assert len(fake.calls) == 1
    return fake.calls[0]["messages"]


def chat(client, text="hello"):
    r = client.post("/api/chat", json={"message": text})
    assert r.status_code == 200, r.text
    return r


def test_tc_7_13_context_message(client, fake_litellm):
    fake_litellm.reply('{"message":"ok"}')
    r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    assert r.status_code == 200
    chat(client)
    msgs = sent_messages(fake_litellm)
    assert msgs[0]["role"] == "system"
    assert msgs[1]["role"] == "system"
    assert msgs[1]["content"].startswith(PREFIX)
    ctx = json.loads(msgs[1]["content"][len(PREFIX):])
    assert ctx == {
        "cash_balance": 8100.0,
        "total_value": 10000.0,
        "positions": [
            {"ticker": "AAPL", "quantity": 10.0, "avg_cost": 190.0, "current_price": 190.0, "unrealized_pnl": 0.0}
        ],
        "watchlist": [{"ticker": t, "price": PRICES.get(t, 100.0)} for t in sorted(SEEDED)],
    }
    assert msgs[-1] == {"role": "user", "content": "hello"}


def test_tc_7_14_twelve_rows_send_ten_most_recent(client, fake_litellm):
    for i in range(1, 13):
        insert_chat_row("user" if i % 2 else "assistant", f"m{i}", f"2026-10-14T00:00:{i:02d}Z")
    chat(client)
    msgs = sent_messages(fake_litellm)
    history = msgs[2:-1]
    assert [m["content"] for m in history] == [f"m{i}" for i in range(3, 13)]
    assert [m["role"] for m in history] == ["user" if i % 2 else "assistant" for i in range(3, 13)]
    assert msgs[-1] == {"role": "user", "content": "hello"}
    assert [m["content"] for m in msgs].count("hello") == 1


def test_tc_7_15_empty_and_short_history(client, fake_litellm):
    chat(client)
    assert len(sent_messages(fake_litellm)) == 3
    fake_litellm.calls.clear()
    # the first turn stored 2 rows; add one more so 3 are stored
    insert_chat_row("user", "extra", "2999-01-01T00:00:00Z")
    chat(client)
    msgs = sent_messages(fake_litellm)
    history = msgs[2:-1]
    assert len(history) == 3
    assert history[-1]["content"] == "extra"
    assert history[0]["content"] == "hello"


def test_tc_7_16_assistant_actions_appended_to_history(client, fake_litellm):
    stored = json.dumps(
        {
            "trades_executed": [{"ticker": "AAPL", "side": "buy", "quantity": 10.0, "price": 190.0}],
            "watchlist_changes_applied": [],
            "errors": [],
        }
    )
    empty = json.dumps({"trades_executed": [], "watchlist_changes_applied": [], "errors": []})
    insert_chat_row("assistant", "bought", "2026-10-14T00:00:01Z", stored)
    insert_chat_row("assistant", "nothing", "2026-10-14T00:00:02Z", empty)
    chat(client)
    history = sent_messages(fake_litellm)[2:-1]
    assert history[0]["content"] == "bought\n\nActions attempted this turn (JSON): " + stored
    assert history[1]["content"] == "nothing"
    assert set(history[0]) == {"role", "content"}


def test_tc_7_17_system_prompt(client, fake_litellm):
    chat(client)
    prompt = sent_messages(fake_litellm)[0]["content"].lower()
    for needle in (
        "trade digital assistant",
        "simulated",
        "not financial advice",
        "composition",
        "risk concentration",
        "p&l",
        "suggest trades",
        "execute trades",
        "watchlist",
        "concise",
        "valid structured json",
    ):
        assert needle in prompt, needle


def test_context_missing_quotes(client, fake_litellm, provider):
    """Spec 3.3: no cached quote -> position omits current_price/unrealized_pnl and adds 0 to
    total_value (Sprint 3 D6); watchlist ticker gets price null."""
    fake_litellm.reply('{"message":"ok"}')
    r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    assert r.status_code == 200
    del provider.prices["AAPL"]
    del provider.prices["NFLX"]
    chat(client)
    ctx = json.loads(sent_messages(fake_litellm)[1]["content"][len(PREFIX):])
    assert ctx["positions"] == [{"ticker": "AAPL", "quantity": 10.0, "avg_cost": 190.0}]
    assert ctx["cash_balance"] == 8100.0
    assert ctx["total_value"] == 8100.0
    by_ticker = {w["ticker"]: w["price"] for w in ctx["watchlist"]}
    assert by_ticker["NFLX"] is None
    assert by_ticker["AAPL"] is None
    assert by_ticker["MSFT"] == PRICES["MSFT"]
    assert [w["ticker"] for w in ctx["watchlist"]] == sorted(SEEDED)

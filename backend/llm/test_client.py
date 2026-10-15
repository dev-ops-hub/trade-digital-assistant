"""TC-7.7, TC-7.8, TC-7.9, TC-7.12: the provider call wrapper."""
import litellm
import pytest

from llm.client import LLMProviderError, get_llm_response
from llm.mock import MOCK_FIXTURES
from llm.schema import LLM_RESPONSE_SCHEMA, LLMOutputError, parse_llm_output

pytestmark = pytest.mark.asyncio

MSGS = [{"role": "user", "content": "hi"}]


async def test_tc_7_7_live_call_shape(fake_litellm, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    fake_litellm.content = '{"message":"x"}'
    assert await get_llm_response(MSGS) == '{"message":"x"}'
    assert len(fake_litellm.calls) == 1
    kw = fake_litellm.calls[0]
    assert kw["model"] == "openrouter/openai/gpt-oss-120b"
    assert kw["extra_body"] == {"provider": {"order": ["cerebras"]}}
    assert kw["messages"] == MSGS
    rf = kw["response_format"]
    assert rf["type"] == "json_schema"
    assert rf["json_schema"]["schema"] == LLM_RESPONSE_SCHEMA
    assert not kw.get("stream")


def _exc_cases():
    return [
        litellm.Timeout("t", "m", "openrouter"),
        litellm.AuthenticationError("bad key sk-test-SECRET", "openrouter", "m"),
        litellm.RateLimitError("slow down", "openrouter", "m"),
        RuntimeError("boom"),
    ]


@pytest.mark.parametrize("idx", range(4))
async def test_tc_7_8_provider_errors_are_wrapped_without_secret(fake_litellm, monkeypatch, idx):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-SECRET")
    fake_litellm.exc = _exc_cases()[idx]
    with pytest.raises(LLMProviderError) as info:
        await get_llm_response(MSGS)
    assert "sk-test-SECRET" not in str(info.value)
    assert "sk-test-SECRET" not in repr(info.value)


async def test_tc_7_9_none_content_becomes_empty_string(fake_litellm):
    fake_litellm.content = None
    raw = await get_llm_response(MSGS)
    assert raw == ""
    with pytest.raises(LLMOutputError):
        parse_llm_output(raw)


@pytest.mark.parametrize("value", ["true", "TRUE", " True "])
async def test_tc_7_12_mock_values_skip_litellm(fake_litellm, monkeypatch, value):
    monkeypatch.setenv("LLM_MOCK", value)
    raw = await get_llm_response(MSGS)
    assert raw in MOCK_FIXTURES.values()
    assert fake_litellm.calls == []


@pytest.mark.parametrize("value", ["false", "", "1", "yes", None])
async def test_tc_7_12_other_values_use_litellm(fake_litellm, monkeypatch, value):
    if value is None:
        monkeypatch.delenv("LLM_MOCK", raising=False)
    else:
        monkeypatch.setenv("LLM_MOCK", value)
    await get_llm_response(MSGS)
    assert len(fake_litellm.calls) == 1

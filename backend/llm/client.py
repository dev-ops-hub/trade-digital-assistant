"""The single place that reads LLM_MOCK or calls LiteLLM (FR-7.2, FR-7.11, FR-7.24)."""
from __future__ import annotations

import logging
import os

import litellm

from llm.mock import select_mock_fixture
from llm.schema import LLM_RESPONSE_SCHEMA

logger = logging.getLogger(__name__)

MODEL = "openrouter/openai/gpt-oss-120b"
EXTRA_BODY = {"provider": {"order": ["cerebras"]}}
# OpenAI-style json_schema wrapper accepted by LiteLLM/OpenRouter; Cerebras strict mode
# needs additionalProperties:false on every object and allows optional (non-required) fields.
RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {"name": "chat_response", "strict": True, "schema": LLM_RESPONSE_SCHEMA},
}


class LLMProviderError(Exception):
    """Any failure of the provider call. Carries no key and no raw provider text."""


def _mock_enabled() -> bool:
    return os.environ.get("LLM_MOCK", "").strip().lower() == "true"


async def get_llm_response(messages: list[dict[str, str]]) -> str:
    """Return the raw text of the model reply (one call, no stream, no retry, no timeout)."""
    if _mock_enabled():
        return select_mock_fixture(messages[-1]["content"])
    try:
        response = await litellm.acompletion(
            model=MODEL,
            messages=messages,
            response_format=RESPONSE_FORMAT,
            extra_body=EXTRA_BODY,
        )
    except Exception as exc:
        logger.error("LLM provider call failed: %s", type(exc).__name__)
        raise LLMProviderError("LLM provider call failed") from None
    try:
        content = response.choices[0].message.content
    except (AttributeError, IndexError, KeyError, TypeError):
        return ""
    return content if isinstance(content, str) else ""

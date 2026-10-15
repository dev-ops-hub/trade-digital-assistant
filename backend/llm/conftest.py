"""Fixtures for the llm package tests: a patched `litellm.acompletion` and a clean env."""
from __future__ import annotations

from types import SimpleNamespace

import litellm
import pytest


class FakeLiteLLM:
    """Replaces `litellm.acompletion`; records kwargs, returns scripted text or raises."""

    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.content: object = '{"message": "x"}'
        self.exc: BaseException | None = None

    async def __call__(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc is not None:
            raise self.exc
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))])


@pytest.fixture
def fake_litellm(monkeypatch) -> FakeLiteLLM:
    fake = FakeLiteLLM()
    monkeypatch.setattr(litellm, "acompletion", fake)
    monkeypatch.delenv("LLM_MOCK", raising=False)
    return fake

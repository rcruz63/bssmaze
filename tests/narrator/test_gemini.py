"""Adaptador Gemini con cliente falso; sin clave no se crea ningún cliente real (R4.7)."""

import asyncio
from typing import Any

import pytest

from telnet_tales.narrator.gemini import GeminiModel
from telnet_tales.narrator.llm_types import Prompt, ProviderError

PROMPT = Prompt(system="sys", user="user text")


class FakeResponse:
    def __init__(self, text: object) -> None:
        self.text = text


class FakeGemini:
    def __init__(self, outcome: object) -> None:
        self.outcome = outcome
        self.calls: list[dict[str, Any]] = []

    async def generate_content(self, *, model: str, contents: str, config: Any) -> Any:  # noqa: ANN401
        self.calls.append({"model": model, "contents": contents, "config": config})
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def test_call_passes_model_text_and_limits() -> None:
    client = FakeGemini(FakeResponse("hola"))
    adapter = GeminiModel("fake-gemini", "KEY-123", client)
    assert asyncio.run(adapter.complete(PROMPT)) == "hola"
    call = client.calls[0]
    assert call["model"] == "fake-gemini" and call["contents"] == "user text"
    assert call["config"].max_output_tokens <= 350
    assert call["config"].system_instruction == "sys"


def test_errors_and_empty_text_become_provider_errors(caplog: pytest.LogCaptureFixture) -> None:
    boom = FakeGemini(RuntimeError("https://x?key=KEY-123"))
    with pytest.raises(ProviderError) as info:
        asyncio.run(GeminiModel("m", "KEY-123", boom).complete(PROMPT))
    assert "KEY-123" not in str(info.value) + caplog.text
    with pytest.raises(ProviderError):
        asyncio.run(GeminiModel("m", "KEY-123", FakeGemini(FakeResponse(None))).complete(PROMPT))

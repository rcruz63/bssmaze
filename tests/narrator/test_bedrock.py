"""Adaptador Bedrock con cliente falso: tiempo, estrangulamiento y credenciales (R4.7)."""

import asyncio
import time
from typing import Any

import pytest

from telnet_tales.narrator import bedrock
from telnet_tales.narrator.bedrock import BedrockModel
from telnet_tales.narrator.llm_types import Prompt, ProviderError

PROMPT = Prompt(system="sys", user="user")


class FakeError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__("secret-account-123456789012")
        self.response = {"Error": {"Code": code}}


class FakeClient:
    def __init__(self, *outcomes: object) -> None:
        self.outcomes = list(outcomes)
        self.calls: list[dict[str, Any]] = []

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome  # type: ignore[return-value]


def reply(text: str) -> dict[str, Any]:
    message = {"content": [{"text": text}]}
    return {"output": {"message": message}, "usage": {"inputTokens": 7, "outputTokens": 3}}


async def no_sleep(_: float) -> None:
    return None


def model(client: FakeClient) -> BedrockModel:
    return BedrockModel("fake-model-id", "us-east-1", client, no_sleep)


def test_request_uses_the_configured_model_and_small_limits() -> None:
    client = FakeClient(reply("hola"))
    assert asyncio.run(model(client).complete(PROMPT)) == "hola"
    call = client.calls[0]
    assert call["modelId"] == "fake-model-id"
    assert call["inferenceConfig"]["maxTokens"] <= 350
    assert model(client).last_usage == (0, 0)


def test_usage_is_recorded() -> None:
    adapter = model(FakeClient(reply("x")))
    asyncio.run(adapter.complete(PROMPT))
    assert adapter.last_usage == (7, 3)


def test_one_retry_on_throttling_then_success() -> None:
    client = FakeClient(FakeError("ThrottlingException"), reply("ok"))
    assert asyncio.run(model(client).complete(PROMPT)) == "ok"
    assert len(client.calls) == 2


def test_second_throttle_fails_without_a_third_call() -> None:
    client = FakeClient(FakeError("ThrottlingException"), FakeError("ThrottlingException"))
    with pytest.raises(ProviderError):
        asyncio.run(model(client).complete(PROMPT))
    assert len(client.calls) == 2


def test_other_errors_are_not_retried_and_hide_the_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = FakeClient(FakeError("AccessDeniedException"))
    with pytest.raises(ProviderError) as info:
        asyncio.run(model(client).complete(PROMPT))
    assert len(client.calls) == 1
    assert "secret-account" not in str(info.value) + caplog.text


def test_missing_credentials_become_a_provider_error() -> None:
    client = FakeClient(Exception("Unable to locate credentials"))
    with pytest.raises(ProviderError):
        asyncio.run(model(client).complete(PROMPT))


def test_malformed_response_is_a_provider_error() -> None:
    with pytest.raises(ProviderError):
        asyncio.run(model(FakeClient({"output": {}})).complete(PROMPT))


def test_timeout_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bedrock, "TIMEOUT_SECONDS", 0.05)

    class Slow(FakeClient):
        def converse(self, **kwargs: Any) -> dict[str, Any]:
            time.sleep(0.3)
            return reply("late")

    with pytest.raises(ProviderError):
        asyncio.run(model(Slow()).complete(PROMPT))

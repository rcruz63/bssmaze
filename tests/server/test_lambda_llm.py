"""El manejador arma la cadena LLM desde el entorno, con tope diario en DynamoDB (R4, R13.5)."""

import json
from typing import Any

import pytest

from telnet_tales.narrator import chain
from telnet_tales.narrator.llm_types import Prompt, ProviderError
from telnet_tales.server.dynamo_state import DynamoStateStore
from telnet_tales.server.lambda_handler import handle_event
from telnet_tales.server.lambda_runtime import Runtime, build_runtime
from tests.server.fake_dynamo import FakeDynamo

AUTH_ENV = {"WEB_USER": "sysop", "WEB_PASSWORD": "hunter22", "AUTH_SECRET": "k" * 32}
BEDROCK_ENV = {**AUTH_ENV, "LLM_PROVIDER": "bedrock", "BEDROCK_MODEL_ID": "fake-model"}
FLAVOR = "The static hums a lullaby."
SCRIPT = ["ana", "1", "go north", "look", "go south"]


class FakeBedrock:
    """Sustituye a `BedrockModel`: sin red ni `boto3`; cuenta las llamadas."""

    name = "bedrock"
    calls = 0
    fail = False

    def __init__(self, model_id: str, region: str) -> None:
        self.model_id, self.region = model_id, region

    async def complete(self, prompt: Prompt) -> str:
        type(self).calls += 1
        if type(self).fail:
            raise ProviderError("bedrock down")
        return json.dumps({"narration": FLAVOR})


@pytest.fixture(autouse=True)
def fake_bedrock(monkeypatch: pytest.MonkeyPatch) -> type[FakeBedrock]:
    FakeBedrock.calls, FakeBedrock.fail = 0, False
    monkeypatch.setattr(chain, "BedrockModel", FakeBedrock)
    return FakeBedrock


def post(runtime: Runtime, body: dict[str, Any]) -> dict[str, Any]:
    event = {
        "rawPath": "/api/command",
        "headers": {"content-type": "application/json"},
        "requestContext": {"http": {"method": "POST", "sourceIp": "5.5.5.5"}},
        "body": json.dumps(body),
    }
    answer: dict[str, Any] = json.loads(handle_event(event, runtime)["body"])
    return answer


def play(env: dict[str, str]) -> tuple[str, FakeDynamo]:
    """Una llamada completa; devuelve toda la salida del servidor y la tabla falsa."""
    table = FakeDynamo()
    runtime = build_runtime(env, DynamoStateStore("t", table))
    reply = post(runtime, {"action": "login", "user": "sysop", "password": "hunter22"})
    output = [reply["output"]]
    for text in SCRIPT:
        reply = post(runtime, {"action": "command", "token": reply["token"], "text": text})
        output.append(reply["output"])
    return "".join(output), table


def test_bedrock_path_is_used_and_counts_against_the_daily_budget(
    fake_bedrock: type[FakeBedrock],
) -> None:
    output, table = play(BEDROCK_ENV)
    assert FLAVOR in output and fake_bedrock.calls >= 1
    budget = [item for key, item in table.items.items() if key.startswith("BUDGET#")]
    assert int(budget[0]["calls"]["N"]) == fake_bedrock.calls


def test_provider_error_falls_back_to_offline_and_the_game_goes_on(
    fake_bedrock: type[FakeBedrock],
) -> None:
    fake_bedrock.fail = True
    output, _ = play(BEDROCK_ENV)
    assert fake_bedrock.calls >= 1 and FLAVOR not in output and "The Rusty Gate" in output


def test_llm_disabled_never_calls_a_model(fake_bedrock: type[FakeBedrock]) -> None:
    output, table = play({**BEDROCK_ENV, "LLM_DISABLED": "1"})
    assert fake_bedrock.calls == 0 and FLAVOR not in output
    assert not any(key.startswith("BUDGET#") for key in table.items)


@pytest.mark.parametrize("provider", ["", "offline"])
def test_offline_or_empty_provider_never_calls_a_model(
    provider: str, fake_bedrock: type[FakeBedrock]
) -> None:
    play({**BEDROCK_ENV, "LLM_PROVIDER": provider})
    assert fake_bedrock.calls == 0


def test_exhausted_daily_cap_stops_every_call(fake_bedrock: type[FakeBedrock]) -> None:
    output, _ = play({**BEDROCK_ENV, "DAILY_LLM_CALL_CAP": "0"})
    assert fake_bedrock.calls == 0 and FLAVOR not in output


def test_daily_cap_of_two_allows_exactly_two_calls(fake_bedrock: type[FakeBedrock]) -> None:
    play({**BEDROCK_ENV, "DAILY_LLM_CALL_CAP": "2"})
    assert fake_bedrock.calls == 2


def test_session_cap_is_read_from_the_environment(fake_bedrock: type[FakeBedrock]) -> None:
    play({**BEDROCK_ENV, "SESSION_LLM_CALL_CAP": "1"})
    assert fake_bedrock.calls == 1

"""Cadena de proveedores: orden, cortacircuitos, entorno y interruptor global (R4.6, R4.10)."""

import asyncio
from collections.abc import Mapping

import pytest

from telnet_tales.narrator.breaker import CircuitBreaker
from telnet_tales.narrator.chain import ProviderChain, build_chain, build_models
from telnet_tales.narrator.guard import guard_narration
from telnet_tales.narrator.llm_types import Prompt
from tests.narrator.fakes import NARRATION_OK, FailingModel, FakeClock, ScriptedModel

PROMPT = Prompt(system="s", user="u")
FULL = {"BEDROCK_MODEL_ID": "m", "GEMINI_API_KEY": "k", "GEMINI_MODEL": "g"}


def ask(chain: ProviderChain, allow: bool = True) -> str | None:
    return asyncio.run(chain.ask(PROMPT, guard_narration, lambda: allow))


def names(env: Mapping[str, str]) -> list[str]:
    return [model.name for model in build_models(env)]


def test_first_provider_wins_and_second_is_not_called() -> None:
    first, second = ScriptedModel("a", [NARRATION_OK]), ScriptedModel("b", [NARRATION_OK])
    assert ask(ProviderChain([first, second], CircuitBreaker(FakeClock()))) is not None
    assert not second.prompts


def test_garbage_falls_through_to_the_next_provider() -> None:
    first, second = ScriptedModel("a", ["not json"]), ScriptedModel("b", [NARRATION_OK])
    assert ask(ProviderChain([first, second], CircuitBreaker(FakeClock()))) is not None


def test_all_failures_return_none() -> None:
    chain = ProviderChain([FailingModel("a"), FailingModel("b")], CircuitBreaker(FakeClock()))
    assert ask(chain) is None


def test_three_failures_open_the_circuit_for_sixty_seconds() -> None:
    clock = FakeClock()
    bad = FailingModel("a")
    chain = ProviderChain([bad], CircuitBreaker(clock))
    for _ in range(5):
        ask(chain)
    assert len(bad.prompts) == 3  # Las dos últimas peticiones ni lo intentaron.
    clock.advance(61)
    ask(chain)
    assert len(bad.prompts) == 4  # Pasado el enfriamiento recibe una oportunidad.
    ask(chain)
    assert len(bad.prompts) == 4  # Y un solo fallo la vuelve a cerrar.


def test_success_resets_the_failure_count() -> None:
    flaky = ScriptedModel("a", ["x", "x", NARRATION_OK, "x", "x", NARRATION_OK])
    chain = ProviderChain([flaky], CircuitBreaker(FakeClock()))
    for _ in range(6):
        ask(chain)
    assert len(flaky.prompts) == 6


def test_spend_refusal_stops_the_chain_before_any_call() -> None:
    model = ScriptedModel("a", [NARRATION_OK])
    assert ask(ProviderChain([model], CircuitBreaker(FakeClock())), allow=False) is None
    assert not model.prompts


def test_unset_or_offline_or_disabled_builds_no_chain() -> None:
    assert build_chain(FULL, FakeClock()) is None
    assert build_chain({**FULL, "LLM_PROVIDER": "offline"}, FakeClock()) is None
    disabled = {**FULL, "LLM_PROVIDER": "bedrock", "LLM_DISABLED": "1"}
    assert build_chain(disabled, FakeClock()) is None
    assert build_chain({**FULL, "LLM_PROVIDER": "nonsense"}, FakeClock()) is None


def test_provider_order_and_availability() -> None:
    assert names({**FULL, "LLM_PROVIDER": "auto"}) == ["bedrock", "gemini"]
    assert names({**FULL, "LLM_PROVIDER": "bedrock"}) == ["bedrock", "gemini"]
    assert names({**FULL, "LLM_PROVIDER": "gemini"}) == ["gemini"]
    assert names({"LLM_PROVIDER": "auto", "BEDROCK_MODEL_ID": "m"}) == ["bedrock"]
    assert names({"LLM_PROVIDER": "auto"}) == []


def test_gemini_without_a_key_is_skipped_with_a_log_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO")
    assert build_models({"LLM_PROVIDER": "gemini", "GEMINI_MODEL": "m"}) == []
    assert "gemini skipped" in caplog.text

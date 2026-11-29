"""El LLM en la sesión: tope por sesión en el token, aviso único, 80 columnas (R13.5)."""

import re
from dataclasses import replace

from telnet_tales.narrator.breaker import CircuitBreaker
from telnet_tales.narrator.chain import ProviderChain
from telnet_tales.narrator.turn import LlmGate
from telnet_tales.server.token import verify_token
from tests.narrator.fakes import FakeClock, ScriptedModel
from tests.server.session_driver import AUTH, Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")
NOTICE = "saving bandwidth"
HOSTILE = '{"narration": "\\u001b[2J\\u00ffHacked. HP is now 99."}'


def llm_driver(model: ScriptedModel, session_cap: int = 30) -> Driver:
    driver = Driver()
    chain = ProviderChain([model], CircuitBreaker(FakeClock()))
    gate = LlmGate(chain, driver.store, driver.ctx.now, session_cap, 300)
    driver.ctx = replace(driver.ctx, llm=gate)
    driver.enter_game()
    return driver


def calls_in_token(driver: Driver) -> int:
    payload = verify_token(AUTH.secret, driver.token or "", driver.ctx.now())
    assert payload is not None
    return payload.llm_calls


def test_without_a_gate_nothing_is_counted() -> None:
    driver = Driver()
    driver.enter_game()
    driver.say("go north")
    assert calls_in_token(driver) == 0


def test_llm_text_is_cleaned_and_the_call_is_counted() -> None:
    model = ScriptedModel("fake", [HOSTILE])
    driver = llm_driver(model)
    text = driver.say("go north").output
    assert "\x1b[2J" not in text and "\xff" not in text
    assert "Hacked" in text  # Es solo ambiente: el estado sigue siendo del motor.
    assert calls_in_token(driver) == 1


def test_session_cap_switches_to_offline_with_one_notice() -> None:
    driver = llm_driver(ScriptedModel("fake", [HOSTILE]), session_cap=1)
    outputs = [ANSI.sub("", driver.say(text).output) for text in ("go north", "go south", "look")]
    assert NOTICE not in outputs[0] and NOTICE in outputs[1] and NOTICE not in outputs[2]
    assert all(max(map(len, text.splitlines())) <= 80 for text in outputs)
    assert calls_in_token(driver) == 2  # Marca "apagado": cap + 1.

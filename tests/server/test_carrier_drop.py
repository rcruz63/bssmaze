"""Caída de portadora en la fachada: guardar, cerrar, retomar y no hacer trampa (R9, P12)."""

import dataclasses
import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.engine.actions import ProposedAction
from telnet_tales.engine.models import GameState
from telnet_tales.engine.rules import apply_action
from telnet_tales.server.schema import CommandResponse
from tests.server.session_driver import STORY, Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")
WALK = ["ana", "1", "go north", "take lantern", "go down", "go east", "go north"]
ATTACK = ProposedAction(action_type="attack")


def plain(text: str) -> str:
    return ANSI.sub("", text).replace("\r\n", "\n")


def in_combat(attacks: int = 0) -> Driver:
    driver = Driver()
    driver.login()
    driver.run(WALK)
    driver.run(["attack"] * attacks)
    return driver


def force(driver: Driver, on: bool = True) -> None:
    driver.ctx = dataclasses.replace(driver.ctx, force_drop=on)


def saved(driver: Driver) -> GameState:
    loaded = driver.store.load("ana")
    assert loaded is not None
    return loaded.state


def reconnect(old: Driver) -> tuple[Driver, CommandResponse]:
    driver = Driver(store=old.store)
    driver.login()
    driver.say("ana")
    return driver, driver.say("1")


def test_forced_drop_saves_the_round_and_closes_the_call() -> None:
    driver = in_combat()
    before = saved(driver)
    force(driver)
    response = driver.say("attack")
    screen = plain(response.output)
    assert response.carrier_dropped and response.ending and response.token is None
    assert "+++ATH0" in screen and "NO CARRIER" in screen
    after = saved(driver)
    assert after.combat == before.combat and after.player == before.player
    assert after.draw_count == before.draw_count + 1


def test_resume_continues_the_same_round_with_the_same_dice() -> None:
    dropped = in_combat()
    force(dropped)
    dropped.say("attack")
    state_at_drop = saved(dropped)
    resumed, entry = reconnect(dropped)
    assert "Carrier restored. Round 1" in plain(entry.output)
    resumed.say("attack")
    expected, _ = apply_action(state_at_drop, ATTACK, STORY)  # Sin repetir tiradas (P12).
    assert saved(resumed) == expected


@pytest.mark.parametrize("flee", [False, True])
def test_drop_does_not_play_or_duplicate_the_round(flee: bool) -> None:
    driver = in_combat(attacks=1)
    before = saved(driver)
    force(driver)
    driver.say("flee" if flee else "attack")
    after = saved(driver)
    assert before.combat is not None and after.combat is not None
    assert after.combat.round == before.combat.round and after.turn == before.turn


def test_spanish_drop_messages() -> None:
    driver = in_combat()
    driver.say("/es")
    force(driver)
    assert "estática" in plain(driver.say("attack").output)


@given(rounds=st.integers(min_value=0, max_value=2))
@settings(max_examples=20, deadline=None)
def test_p12_drop_at_any_round_then_resume_matches_the_engine(rounds: int) -> None:
    driver = in_combat(attacks=rounds)
    if saved(driver).combat is None:
        return  # El combate ya acabó antes de la caída: no hay ronda que cortar.
    force(driver)
    driver.say("attack")
    state_at_drop = saved(driver)
    resumed, _ = reconnect(driver)
    resumed.say("attack")
    assert saved(resumed) == apply_action(state_at_drop, ATTACK, STORY)[0]


def test_dev_drop_command_only_exists_in_dev_mode() -> None:
    plain_driver = in_combat()
    assert not plain_driver.say("/drop").carrier_dropped
    dev = in_combat()
    dev.ctx = dataclasses.replace(dev.ctx, dev_mode=True)
    assert dev.say("/drop").carrier_dropped and saved(dev).combat is not None


def test_dev_drop_outside_combat_does_nothing() -> None:
    driver = Driver()
    driver.ctx = dataclasses.replace(driver.ctx, dev_mode=True)
    driver.enter_game()
    assert not driver.say("/drop").carrier_dropped


def test_drop_chance_one_drops_without_any_force() -> None:
    driver = in_combat()
    driver.ctx = dataclasses.replace(driver.ctx, drop_chance=1.0)
    assert driver.say("attack").carrier_dropped

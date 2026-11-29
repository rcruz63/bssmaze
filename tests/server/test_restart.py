"""Pruebas de `/restart`, de la ayuda de ajustes y de los turnos sin repetir la sala."""

import re
from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.server.game import new_game
from telnet_tales.server.memory_store import MemoryStore
from tests.server.session_driver import STORY, Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    return ANSI.sub("", text).replace("\r\n", "\n")


def test_restart_wipes_progress_and_starts_a_new_game() -> None:
    driver = Driver()
    driver.enter_game("ana")
    driver.run(["go north", "take lantern"])
    output = plain(driver.say("/restart").output)
    assert "wipes the slate" in output and "The Rusty Gate" in output
    saved = driver.store.load("ana")
    assert saved is not None and saved.state == new_game("ana", STORY, 7)


def test_restart_works_from_the_menu_and_in_spanish() -> None:
    driver = Driver()
    driver.login()
    driver.say("ana")
    driver.say("/es")
    assert "borra la pizarra" in plain(driver.say("/restart").output)


def test_restart_before_choosing_a_handle_is_not_a_command() -> None:
    driver = Driver()
    driver.login()
    assert "Enter your handle" in plain(driver.say("/restart").output)


@settings(max_examples=100, deadline=None)
@given(
    seed=st.integers(min_value=0, max_value=2**32 - 1),
    moves=st.lists(st.sampled_from(["go north", "take lantern", "look"]), max_size=4),
    twice=st.booleans(),
)
def test_restart_resets_to_new_game_and_is_idempotent(
    seed: int, moves: list[str], twice: bool
) -> None:
    driver = Driver(MemoryStore())
    driver.ctx = replace(driver.ctx, new_seed=lambda: seed)
    driver.enter_game("ana")
    driver.run(moves)
    driver.say("/restart")
    if twice:
        driver.say("/restart")  # Repetirla no cambia nada: el mismo resultado.
    saved = driver.store.load("ana")
    assert saved is not None and saved.state == new_game("ana", STORY, seed)


def test_restart_without_a_save_still_starts_fresh() -> None:
    driver = Driver()
    driver.enter_game("ana")
    driver.store.delete("ana")
    driver.say("/restart")
    assert driver.store.load("ana") is not None

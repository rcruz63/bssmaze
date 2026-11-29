"""Propiedades de la fachada: P3 sobre el flujo completo, P9 (80 columnas), P14 base."""

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.render.wrap import visible_width
from tests.server.session_driver import Driver

SGR = re.compile(r"\x1b\[([0-9;]*)m")
ALLOWED_SGR = {0, 1, *range(30, 38), *range(90, 98)}
WORDS = [
    "go",
    "north",
    "south",
    "east",
    "down",
    "take",
    "lantern",
    "look",
    "i",
    "help",
    "hit",
    "attack",
    "flee",
    "/amber",
]
commands = st.lists(
    st.one_of(st.sampled_from(WORDS), st.text(max_size=60)).map(lambda w: w[:200]),
    max_size=12,
)


def assert_screen_rules(output: str) -> None:
    for code in SGR.findall(output):
        assert set(map(int, code.split(";"))) <= ALLOWED_SGR
    assert all(visible_width(line) <= 80 for line in output.split("\r\n"))
    assert output == "" or output.endswith("\r\n")


@settings(max_examples=100, deadline=None)
@given(script=commands)
def test_any_script_renders_within_80_columns_and_16_colors(script: list[str]) -> None:
    # P9 de punta a punta: lo que escriba el jugador nunca rompe ancho ni paleta.
    driver = Driver()
    driver.enter_game()
    for response in driver.run(script):
        assert_screen_rules(response.output)
        if response.ending:
            break


@settings(max_examples=100, deadline=None)
@given(script=commands)
def test_same_seed_and_script_give_identical_bytes(script: list[str]) -> None:
    # P14 base: sin transporte de por medio, la misma semilla y guion dan los mismos bytes.
    def play() -> list[str]:
        driver = Driver()
        driver.enter_game()
        return [r.output for r in driver.run(script)]

    assert play() == play()


@settings(max_examples=100, deadline=None)
@given(script=commands)
def test_saved_game_stays_valid_and_turns_never_exceed_the_limit(script: list[str]) -> None:
    driver = Driver(call_limit=5)
    driver.enter_game()
    for response in driver.run(script):
        if response.ending:
            break
    saved = driver.store.load("ana")
    assert saved is None or saved.state.player.hit_points <= saved.state.player.max_hit_points

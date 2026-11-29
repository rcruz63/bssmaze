"""Pulido 15.1: mapa sin spoilers, boletines rotativos y pantalla de título."""

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.engine.models import GameState
from telnet_tales.render.pipeline import RenderOptions, render_lines
from telnet_tales.render.wrap import visible_width
from telnet_tales.server import screens
from telnet_tales.server.map_view import map_blocks
from tests.server.session_driver import STORY, Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")
SECRET_LABELS = ("Ossuary", "Cellar", "Crypt", "Static", "Alley")
WALK = ["go north", "take lantern", "go east", "go north", "go north"]


def plain(text: str) -> str:
    return ANSI.sub("", text)


def mapped(driver: Driver) -> str:
    return plain(driver.say("map").output)


def test_map_at_the_start_shows_only_the_gate_and_one_unknown_room() -> None:
    driver = Driver()
    driver.enter_game()
    text = mapped(driver)
    assert "Gate" in text and "[    ?     ]" in text
    assert not any(label in text for label in SECRET_LABELS)


def test_map_grows_with_the_rooms_you_visit_and_hides_the_rest() -> None:
    driver = Driver()
    driver.enter_game()
    driver.run(WALK)
    text = mapped(driver)
    assert all(label in text for label in ("Gate", "Hall", "Fork", "Bend", "Hatch"))
    assert not any(label in text for label in SECRET_LABELS)


def test_hidden_exit_is_not_drawn_until_revealed() -> None:
    driver = Driver()
    driver.enter_game()
    driver.run(["go north", "go east", "go north"])
    assert "Alley" not in mapped(driver)  # `gap` sigue oculta: la sala no se filtra.


def turns_left(driver: Driver) -> int:
    match = re.search(r"left: (\d+) turns", plain(driver.say("look").output))
    assert match is not None
    return int(match.group(1))


def test_map_costs_no_turn_and_changes_no_state() -> None:
    driver = Driver()
    driver.enter_game()
    before, first = driver.store.load("ana"), turns_left(driver)
    driver.say("map")
    assert driver.store.load("ana") == before
    assert turns_left(driver) == first - 1  # Solo gastó el segundo `look`, no el mapa.


def test_map_lines_fit_80_columns_for_every_visited_set() -> None:
    state = GameState.model_validate({**_start().model_dump(), "visited": set(STORY.nodes)})
    lines = render_lines(map_blocks(state, STORY, "en"), RenderOptions(columns=80))
    assert max(visible_width(line) for line in lines) <= 80


def _start() -> GameState:
    driver = Driver()
    driver.enter_game()
    saved = driver.store.load("ana")
    assert saved is not None
    return saved.state


def test_every_playable_room_has_a_unique_map_spot() -> None:
    spots = [n.map_spot for n in STORY.nodes.values() if not n.is_ending]
    assert all(spot is not None for spot in spots)
    assert len({(s.x, s.y) for s in spots if s}) == len(spots)


@settings(max_examples=50, deadline=None)
@given(seed=st.integers(0, 2**32))
def test_bulletins_are_deterministic_distinct_and_exist(seed: int) -> None:
    keys = screens.bulletin_keys(seed)
    assert keys == screens.bulletin_keys(seed) and len(set(keys)) == 2
    assert all(
        key in __import__("telnet_tales.render.i18n", fromlist=["x"]).load_catalog("en")
        for key in keys
    )


def test_all_eight_bulletins_come_up_across_seeds() -> None:
    shown = {key for seed in range(8) for key in screens.bulletin_keys(seed)}
    assert len(shown) == 8


def test_login_screen_has_art_and_tagline_within_80_columns() -> None:
    lines = [plain(line) for line in render_lines(screens.login_screen("en"), RenderOptions())]
    text = "\n".join(lines)
    assert "THE TELNET TALES BBS" in text and "Summoning the ghost" in text
    assert max(visible_width(line) for line in lines) <= 80

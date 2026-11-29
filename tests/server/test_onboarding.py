"""Guía de entrada: aviso de alias, ayuda de login y menú (playtest del 29 nov)."""

import re

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.server.handle_rules import RESERVED_HANDLES
from telnet_tales.server.token import TokenPayload, verify_token
from tests.server.session_driver import AUTH, Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")
RULE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,15}")


def plain(text: str) -> str:
    return ANSI.sub("", text).replace("\r\n", "\n")


def payload_of(driver: Driver) -> TokenPayload:
    payload = verify_token(AUTH.secret, driver.token or "", float(next(driver.clock)))
    assert payload is not None
    return payload


def test_handle_prompt_explains_the_rule_and_points_to_help() -> None:
    screen = plain(Driver().login().output)
    assert "Enter your handle (letters and digits, up to 16, e.g. ANA):" in screen
    assert "Type HELP at any time." in screen


@pytest.mark.parametrize("word", ["help", "?", "HELP"])
def test_help_at_the_handle_prompt_explains_and_asks_again(word: str) -> None:
    driver = Driver()
    driver.login()
    screen = plain(driver.say(word).output)
    assert "Example: ANA" in screen and "Enter your handle" in screen
    assert payload_of(driver).phase == "handle" and payload_of(driver).handle is None
    assert "Door games" in plain(driver.say("ana").output)


@pytest.mark.parametrize("word", [*sorted(RESERVED_HANDLES - {"help", "?"}), "/x", "1", "007"])
def test_command_words_are_not_handles(word: str) -> None:
    driver = Driver()
    driver.login()
    screen = plain(driver.say(word).output)
    assert "not a handle" in screen and "Enter your handle" in screen
    assert payload_of(driver).handle is None and "Door games" not in screen


def test_spanish_prompt_and_help_after_slash_es() -> None:
    driver = Driver()
    driver.login()
    driver.say("/es")
    screen = plain(driver.say("help").output)
    assert "Empieza por letra" in screen and "Escribe tu alias" in screen


@pytest.mark.parametrize("text", ["", "9lives", "-x", "bad handle", "x" * 17, "ñu"])
def test_handles_outside_the_rule_ask_again(text: str) -> None:
    driver = Driver()
    driver.login()
    assert "will not do" in plain(driver.say(text).output)
    assert payload_of(driver).phase == "handle"


@given(text=st.text(max_size=40))
@settings(max_examples=100, deadline=None)
def test_any_text_becomes_a_valid_handle_or_changes_nothing(text: str) -> None:
    driver = Driver()
    driver.login()
    driver.say(text)
    after = payload_of(driver)
    if after.phase == "menu":
        handle = after.handle or ""
        assert RULE.fullmatch(handle) and handle.lower() not in RESERVED_HANDLES
    else:
        assert after.phase == "handle" and after.handle is None


@pytest.mark.parametrize("word", ["help", "?"])
def test_menu_help_says_what_to_type(word: str) -> None:
    driver = Driver()
    driver.login()
    driver.say("ana")
    screen = plain(driver.say(word).output)
    assert "Type 1 to play The Haunted Maze, Q to hang up." in screen
    assert "[1] The Haunted Maze" in screen and payload_of(driver).phase == "menu"


def test_menu_invalid_choice_repeats_the_valid_choices() -> None:
    driver = Driver()
    driver.login()
    driver.say("ana")
    screen = plain(driver.say("zzz").output)
    assert "Valid choices: 1 (play) or Q (hang up)." in screen and "[Q] Hang up" in screen


def test_game_banner_points_to_help() -> None:
    driver = Driver()
    driver.login()
    driver.say("ana")
    assert "Type HELP for commands." in plain(driver.say("1").output)

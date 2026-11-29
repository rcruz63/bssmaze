"""La ayuda lista los ajustes `/` y el aviso de `/es` (playtest)."""

import re

from tests.server.session_driver import Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    return ANSI.sub("", text).replace("\r\n", "\n")


def test_help_lists_every_setting_command_in_both_languages() -> None:
    driver = Driver()
    driver.enter_game()
    english = plain(driver.say("help").output)
    for command in ("/green", "/amber", "/en", "/es", "/ascii", "/utf8", "/restart"):
        assert command in english
    assert "plain ASCII (+ - |)" in english and "Story text stays in English" in english
    driver.say("/es")
    assert "caracteres de caja" in plain(driver.say("help").output)


def test_es_confirmation_says_story_stays_english() -> None:
    driver = Driver()
    driver.enter_game()
    assert "Story text stays in English" in plain(driver.say("/es").output)


def test_help_lists_the_combat_commands_in_both_languages() -> None:
    driver = Driver()
    driver.enter_game()
    assert "attack" in plain(driver.say("help").output) and "flee" in plain(
        driver.say("help").output
    )
    driver.say("/es")
    assert "En una pelea" in plain(driver.say("help").output)

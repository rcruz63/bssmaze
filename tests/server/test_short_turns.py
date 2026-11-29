"""`take` e `inventory` solo imprimen su resultado, sin repetir la sala (playtest)."""

import re

from tests.server.session_driver import Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    return ANSI.sub("", text).replace("\r\n", "\n")


ROOM_MARK = "Exits:"


def test_take_and_inventory_do_not_reprint_the_room() -> None:
    driver = Driver()
    driver.enter_game()
    driver.run(["go north"])
    taken = plain(driver.say("take lantern").output)
    carried = plain(driver.say("inventory").output)
    assert "You take the lantern." in taken and ROOM_MARK not in taken
    assert "You carry: lantern." in carried and ROOM_MARK not in carried
    assert ROOM_MARK in plain(driver.say("look").output)


def test_taking_a_carried_item_says_you_already_carry_it() -> None:
    driver = Driver()
    driver.enter_game()
    driver.run(["go north", "take lantern"])
    again = plain(driver.say("take lantern").output)
    assert "You already carry the lantern." in again
    driver.say("/es")
    assert "Ya llevas: lantern." in plain(driver.say("take lantern").output)

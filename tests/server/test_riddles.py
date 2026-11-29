"""Acertijo de la escotilla de punta a punta por la fachada: descubrir, responder, ganar."""

import re
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.server.saves import SaveGame
from tests.server.session_driver import Driver

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    return ANSI.sub("", text)


def exits_line(text: str) -> str:
    return next(line for line in plain(text).splitlines() if line.startswith("Exits:"))


def to_riddle_room(driver: Driver) -> None:
    driver.enter_game()
    driver.run(["go north", "go east", "go north", "go north"])


def test_hatch_exit_is_hidden_until_the_riddle_is_solved() -> None:
    driver = Driver()
    to_riddle_room(driver)
    room = driver.say("look")
    assert "hatch" not in exits_line(room.output)
    assert "What has keys but opens no door?" in plain(room.output)
    refused = driver.say("go hatch")
    assert "such way" in plain(refused.output)
    solved = driver.say("answer a keyboard")
    assert "A new way opens: hatch" in plain(solved.output)
    assert "hatch" in exits_line(driver.say("look").output)


def test_every_accepted_answer_opens_the_hatch() -> None:
    for answer in ("keyboard", "Piano.", "the typewriter", "computer keyboard", "say keyboard"):
        driver = Driver()
        to_riddle_room(driver)
        text = answer if answer.startswith("say") else f"answer {answer}"
        assert "A new way opens" in plain(driver.say(text).output), answer


def test_wrong_answer_is_funny_and_leaves_the_exit_hidden() -> None:
    driver = Driver()
    to_riddle_room(driver)
    wrong = driver.say("answer a toaster")
    assert wrong.ok and "new way" not in plain(wrong.output)
    assert "hatch" not in exits_line(driver.say("look").output)


def test_hint_is_progressive_and_limited_to_three_per_call() -> None:
    driver = Driver()
    to_riddle_room(driver)
    hints = [plain(driver.say("hint").output) for _ in range(3)]
    assert "desk" in hints[0] and "music" in hints[1] and "right now" in hints[2]
    assert "closed" in plain(driver.say("hint").output)
    driver.say("quit")


def test_a_new_call_gives_the_hints_back_and_keeps_the_reveal() -> None:
    first = Driver()
    to_riddle_room(first)
    first.run(["answer keyboard", "hint", "hint", "hint"])
    second = Driver(store=first.store)
    second.enter_game()
    assert "SysOp hint" in plain(second.say("hint").output)
    saved = first.store.load("ana")
    assert isinstance(saved, SaveGame) and "maze_d:hatch" in saved.state.revealed_exits


def test_search_finds_the_gap_in_the_hedge_once() -> None:
    driver = Driver()
    driver.enter_game()
    driver.run(["go north", "go east", "go north"])
    assert "gap" not in exits_line(driver.say("look").output)
    assert "A new way opens: gap" in plain(driver.say("search").output)
    assert "gap" in exits_line(driver.say("look").output)
    assert "hedge" in plain(driver.say("search").output)
    assert driver.say("go gap").ok


def test_search_in_a_plain_room_finds_only_regret() -> None:
    driver = Driver()
    driver.enter_game()
    assert "regret" in plain(driver.say("search").output)


@settings(max_examples=30, deadline=None)
@given(st.text(max_size=60))
def test_any_answer_text_gets_a_normal_reply(text: str) -> None:
    driver = Driver()
    to_riddle_room(driver)
    response = driver.say(f"answer {text}")
    assert response.ok and all(len(line) <= 80 for line in plain(response.output).split("\r\n"))


GOLDEN = Path(__file__).parent / "golden" / "riddle_path.ans"
RIDDLE_SCRIPT = [
    *("ana", "1", "go north", "go east", "go north", "go north", "hatch", "hint"),
    *("answer toaster", "say The Keyboard!", "look", "go hatch"),
]


def transcript() -> bytes:
    driver = Driver()
    responses = [driver.login(), *driver.run(RIDDLE_SCRIPT)]
    return "".join(f"{r.output}\x00\r\n" for r in responses).encode("utf-8")


def test_riddle_path_matches_the_golden_file() -> None:
    assert transcript() == GOLDEN.read_bytes()


def test_the_game_is_won_through_the_riddle_hatch() -> None:
    driver = Driver()
    driver.enter_game()
    driver.run(["go north", "go east", "go north", "go north", "answer piano", "go hatch"])
    driver.run(["go east", *["attack"] * 0])
    driver.finish_fight()
    driver.run(["take iron key", "go north", "go north"])
    driver.finish_fight()
    last = driver.say("go exit")
    assert "NO CARRIER" in plain(last.output) and last.ending
    assert "Iron Key" in plain(last.output)

"""El parser offline entiende answer, say, search y hint (el LLM solo propone lo mismo)."""

from telnet_tales.narrator.context import build_context
from telnet_tales.narrator.parser import interpret_text
from tests.engine.riddle_fixture import make_riddle_game, make_riddle_story

CONTEXT = build_context(make_riddle_game(), make_riddle_story())


def test_answer_and_say_become_answer_actions() -> None:
    for text in ("answer a keyboard", "say keyboard!", "ANSWER   The Piano"):
        action = interpret_text(text, CONTEXT)
        assert action.action_type == "answer" and action.target


def test_search_and_hint_need_no_target() -> None:
    assert interpret_text("search", CONTEXT).action_type == "search"
    assert interpret_text("hint", CONTEXT).action_type == "hint"


def test_hidden_exit_is_not_a_bare_command() -> None:
    assert interpret_text("hatch", CONTEXT).action_type == "help"
    assert "hatch" not in CONTEXT.visible_exits

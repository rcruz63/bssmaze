"""Acertijos, búsqueda y pistas: P3 (rechazo puro), P7 (lista blanca) y salidas ocultas."""

from hypothesis import example, given, settings
from hypothesis import strategies as st

from telnet_tales.engine.actions import RejectionReason, parse_proposed_action
from telnet_tales.engine.models import GameState
from telnet_tales.engine.reveal import visible_exits
from telnet_tales.engine.riddles import MAX_HINTS_PER_CALL, normalize_answer
from telnet_tales.engine.rules import apply_action
from tests.engine.riddle_fixture import act, make_riddle_game, make_riddle_story

STORY = make_riddle_story()
ROOM = STORY.nodes["room"]


def labels(state: GameState) -> list[str]:
    return [e.label for e in visible_exits(state, ROOM)]


def progress(state: GameState) -> tuple[object, ...]:
    return (state.node_id, state.revealed_exits, state.player)


@settings(max_examples=100, deadline=None)
@example("")
@example("\u0130 \u00df")
@given(st.text())
def test_normalize_never_raises_and_is_idempotent(text: str) -> None:
    once = normalize_answer(text)  # P13-like: normalizar dos veces no cambia nada.
    assert normalize_answer(once) == once


def test_normalize_drops_case_punctuation_and_articles() -> None:
    assert normalize_answer("  The KEY-board!! ") == "key board"
    assert normalize_answer("A Keyboard.") == "keyboard"


def test_hidden_exit_is_not_listed_nor_usable() -> None:
    state = make_riddle_game()
    assert labels(state) == ["out"]
    same, result = apply_action(state, act("move", "hatch"), STORY)
    assert result.rejection and result.rejection.reason == RejectionReason.NO_SUCH_EXIT
    assert same == state


def test_correct_answer_reveals_the_hatch() -> None:
    state, result = apply_action(make_riddle_game(), act("answer", "A Keyboard!"), STORY)
    assert result.ok and result.events[0].kind == "riddle_solved"
    assert labels(state) == ["out", "hatch"]
    moved, _ = apply_action(state, act("move", "hatch"), STORY)
    assert moved.node_id == "end"


def test_wrong_answer_is_funny_and_costs_only_a_turn() -> None:
    before = make_riddle_game()
    state, result = apply_action(before, act("answer", "toaster"), STORY)
    assert result.ok and result.events[0].kind == "riddle_wrong"
    assert progress(state) == progress(before) and state.turn == 1


def test_wrong_answers_eventually_give_a_free_hint() -> None:
    state = make_riddle_game()
    state, first = apply_action(state, act("answer", "x"), STORY)
    state, second = apply_action(state, act("answer", "y"), STORY)
    assert [e.kind for e in first.events] == ["riddle_wrong"]
    assert [e.kind for e in second.events] == ["riddle_wrong", "hint"]
    assert state.hints_used == 0  # La pista gratis no gasta el tope.


@settings(max_examples=100, deadline=None)
@given(st.lists(st.text(max_size=30), max_size=8))
def test_wrong_answers_never_change_progress(answers: list[str]) -> None:
    state = make_riddle_game()
    for text in answers:
        if normalize_answer(text) in {"keyboard", "piano"}:
            continue
        state, result = apply_action(state, act("answer", text or "?"), STORY)
        assert progress(state) == progress(make_riddle_game()) or not result.ok


def test_search_reveals_once() -> None:
    state, found = apply_action(make_riddle_game(), act("search"), STORY)
    assert found.events[0].kind == "search_found" and "gap" in labels(state)
    _, again = apply_action(state, act("search"), STORY)
    assert again.events[0].kind == "search_nothing"


def test_answer_without_riddle_is_rejected() -> None:
    state = make_riddle_game().model_copy(update={"node_id": "end"})
    story = STORY.model_copy(
        update={
            "nodes": {**STORY.nodes, "end": ROOM.model_copy(update={"riddle": None, "id": "end"})}
        }
    )
    _, result = apply_action(state, act("answer", "keyboard"), story)
    assert result.rejection and result.rejection.reason == RejectionReason.NO_RIDDLE


def test_hints_are_progressive_and_capped() -> None:
    state = make_riddle_game()
    seen: list[str] = []
    for _ in range(MAX_HINTS_PER_CALL):
        state, result = apply_action(state, act("hint"), STORY)
        seen.append(result.events[0].detail)
    assert seen == list(ROOM.hints)
    same, result = apply_action(state, act("hint"), STORY)
    assert result.rejection and result.rejection.reason == RejectionReason.HINTS_EXHAUSTED
    assert same == state


def test_new_verbs_are_on_the_allow_list() -> None:
    for kind in ("answer", "search", "hint"):
        assert (
            parse_proposed_action({"action_type": kind, "target": "x"}).__class__.__name__
            == "ProposedAction"
        )


@settings(max_examples=100, deadline=None)
@given(st.lists(st.sampled_from(["answer", "search", "hint", "look", "move"]), max_size=10))
def test_hidden_exit_listed_if_and_only_if_revealed(kinds: list[str]) -> None:
    state = make_riddle_game()
    for kind in kinds:
        target = "keyboard" if kind == "answer" else "out" if kind == "move" else None
        state, _ = apply_action(state, act(kind, target), STORY)  # type: ignore[arg-type]
        if state.node_id != "room":
            return
        for exit_ in ROOM.exits:
            revealed = f"room:{exit_.label}" in state.revealed_exits
            assert (exit_.label in labels(state)) == (revealed or not exit_.hidden)


def test_reveal_survives_save_and_load() -> None:
    state, _ = apply_action(make_riddle_game(), act("answer", "piano"), STORY)
    again = GameState.model_validate_json(state.model_dump_json())
    assert again == state and "hatch" in labels(again)


def test_old_saves_without_the_new_fields_still_load() -> None:
    data = make_riddle_game().model_dump(mode="json", exclude={"revealed_exits", "hints_used"})
    assert GameState.model_validate(data).revealed_exits == frozenset()

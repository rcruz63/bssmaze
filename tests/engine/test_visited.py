"""Salas visitadas: base del mapa (propiedad nueva P18: `visited` solo crece y es coherente)."""

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.engine.actions import ProposedAction
from telnet_tales.engine.models import GameState
from telnet_tales.engine.rules import apply_action
from tests.engine.story_fixture import make_game, make_story

STORY = make_story()
MOVES = st.lists(st.sampled_from(["north", "south", "vault", "climb", "nowhere"]), max_size=12)


def step(state: GameState, label: str) -> GameState:
    action = ProposedAction(action_type="move", target=label)
    return apply_action(state, action, STORY)[0]


def test_moving_records_the_room_left_and_the_room_entered() -> None:
    state = step(make_game(), "north")
    assert state.visited == {"gate", "hall"}


def test_rejected_move_leaves_visited_untouched() -> None:
    assert step(make_game(), "nowhere").visited == frozenset()


def test_old_state_without_visited_still_loads() -> None:
    data = make_game().model_dump(mode="json", exclude={"visited"})
    assert GameState.model_validate(data).visited == frozenset()


@settings(max_examples=100, deadline=None)
@given(labels=MOVES)
def test_p18_visited_only_grows_and_includes_the_current_room(labels: list[str]) -> None:
    state = make_game()
    for label in labels:
        before = state.visited
        state = step(state, label)
        assert before <= state.visited
        assert state.node_id in state.visited or state.visited == frozenset()
    assert state.visited <= set(STORY.nodes)

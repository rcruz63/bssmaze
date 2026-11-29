"""Caída de portadora: determinismo, extremos 0 y 1, P4 y P12 (guardar y retomar)."""

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from telnet_tales.engine.actions import GameEvent, ProposedAction
from telnet_tales.engine.carrier import decide_drop, drop_roll
from telnet_tales.engine.combat_tuning import DROP_CHANCE
from telnet_tales.engine.models import GameState
from telnet_tales.engine.rules import apply_action
from tests.engine.test_combat import ATTACK, FLEE, enter_lair, make_story

STORY = make_story()
seeds = st.integers(min_value=0, max_value=2**32 - 1)
actions = st.lists(st.sampled_from([ATTACK, FLEE]), min_size=1, max_size=30)


def dropped(events: tuple[GameEvent, ...]) -> bool:
    return any(event.kind == "carrier_dropped" for event in events)


def play(
    state: GameState, script: list[ProposedAction], chance: float, reload: bool
) -> list[GameState]:
    """Juega el guion; con `reload`, tras cada caída guarda a JSON y retoma (P12)."""
    states = [state]
    for action in script:
        if states[-1].combat is None:
            break
        nxt, result = apply_action(states[-1], action, STORY, drop_chance=chance)
        if reload and dropped(result.events):
            nxt = GameState.model_validate_json(nxt.model_dump_json())
        states.append(nxt)
    return states


@given(seed=seeds, count=st.integers(min_value=0, max_value=500))
@settings(max_examples=100, deadline=None)
def test_p12_extremes_zero_never_and_one_always_drops(seed: int, count: int) -> None:
    state = enter_lair(seed).model_copy(update={"draw_count": count})
    never, after_never = decide_drop(state, 0.0)
    always, after_always = decide_drop(state, 1.0)
    assert not never and always
    assert after_never.draw_count == after_always.draw_count == count + 1


@given(seed=seeds, count=st.integers(min_value=0, max_value=500), chance=st.floats(0, 1))
@settings(max_examples=100, deadline=None)
def test_decision_is_deterministic_and_counts_one_draw(
    seed: int, count: int, chance: float
) -> None:
    state = enter_lair(seed).model_copy(update={"draw_count": count})
    first = decide_drop(state, chance)
    assert first == decide_drop(state, chance)
    assert first[1].draw_count == count + 1 and first[1].seed == seed
    assert decide_drop(state, 0.0, force_drop=True)[0]


@pytest.mark.parametrize("chance", [-0.1, 1.1])
def test_chance_outside_zero_one_is_an_error(chance: float) -> None:
    with pytest.raises(ValueError, match="drop_chance"):
        decide_drop(enter_lair(), chance)


def test_default_chance_is_close_to_eight_percent_over_many_draws() -> None:
    hits = sum(drop_roll(1, count) < DROP_CHANCE for count in range(5000))
    assert 0.06 < hits / 5000 < 0.10


def test_a_drop_skips_the_round_and_keeps_the_fight_intact() -> None:
    before = enter_lair()
    after, result = apply_action(before, ATTACK, STORY, drop_chance=1.0)
    assert dropped(result.events) and result.ok and result.events[0].detail == "1"
    assert after.combat == before.combat and after.player == before.player
    assert after.draw_count == before.draw_count + 1 and after.turn == before.turn


def test_disabled_carrier_changes_nothing_and_spends_no_draw() -> None:
    state = enter_lair()
    assert apply_action(state, ATTACK, STORY) == apply_action(state, ATTACK, STORY, None, False)
    outside, _ = apply_action(state, ProposedAction(action_type="look"), STORY, drop_chance=1.0)
    assert outside.draw_count == state.draw_count  # `look` no abre ronda: no hay decisión.


@given(seed=seeds, script=actions, chance=st.floats(0, 1))
@example(seed=1, script=[ATTACK] * 10, chance=1.0)
@settings(max_examples=100, deadline=None)
def test_p12_drop_save_and_load_equals_playing_straight(
    seed: int, script: list[ProposedAction], chance: float
) -> None:
    straight = play(enter_lair(seed), script, chance, reload=False)
    resumed = play(enter_lair(seed), script, chance, reload=True)
    assert straight == resumed


@given(seed=seeds, script=actions, chance=st.floats(0, 1))
@settings(max_examples=100, deadline=None)
def test_p4_and_rounds_hold_with_drops(
    seed: int, script: list[ProposedAction], chance: float
) -> None:
    states = play(enter_lair(seed), script, chance, reload=True)
    for before, after in zip(states, states[1:], strict=False):
        assert 0 <= after.player.hit_points <= after.player.max_hit_points
        if before.combat and after.combat and after.draw_count == before.draw_count + 1:
            assert (
                after.combat.round == before.combat.round
            )  # Una caída nunca duplica ni salta ronda.

"""Pruebas del combate: reglas, P4 (vida acotada) y determinismo por semilla (R3)."""

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from telnet_tales.engine.actions import ProposedAction, RejectionReason
from telnet_tales.engine.combat import NoDefeatEndingError, defeated_flag, start_if_encounter
from telnet_tales.engine.models import GameState, Player, Stats
from telnet_tales.engine.rules import apply_action
from telnet_tales.engine.story_models import Encounter, Exit, Story, StoryNode

ATTACK = ProposedAction(action_type="attack")
FLEE = ProposedAction(action_type="flee")
MOVE_BACK = ProposedAction(action_type="move", target="back")
MAX_ROUNDS = 400  # Cota holgada: cada bando acierta al menos con un 20 natural (5 %).


def make_story(with_defeat: bool = True) -> Story:
    nodes = [
        StoryNode(id="start", title="S", text="s", exits=(Exit(label="in", target_id="lair"),)),
        StoryNode(
            id="lair",
            title="L",
            text="l",
            exits=(Exit(label="back", target_id="start"),),
            items=("gem",),
            encounter="rat",
        ),
        StoryNode(id="dead", title="D", text="d", is_ending=True, outcome="defeat"),
    ]
    if not with_defeat:
        nodes.pop()
    rat = Encounter(id="rat", name="Rat", hit_points=6, attack_bonus=1, damage=2)
    return Story(start="start", nodes={n.id: n for n in nodes}, encounters={"rat": rat})


def new_state(seed: int = 1, brawn: int = 2, hit_points: int = 20) -> GameState:
    stats = Stats(wits=1, brawn=brawn, luck=2)
    player = Player(handle="ana", hit_points=hit_points, max_hit_points=20, stats=stats)
    return GameState(seed=seed, player=player, node_id="start")


def enter_lair(seed: int = 1, hit_points: int = 20) -> GameState:
    state, result = apply_action(
        new_state(seed, hit_points=hit_points),
        ProposedAction(action_type="move", target="in"),
        make_story(),
    )
    assert result.ok
    return state


def fight(state: GameState, story: Story, action: ProposedAction) -> list[GameState]:
    """Repite una acción hasta que acaba el combate; devuelve todos los estados."""
    states = [state]
    while states[-1].combat is not None and len(states) < MAX_ROUNDS:
        states.append(apply_action(states[-1], action, story)[0])
    return states


def test_entering_an_encounter_node_starts_combat() -> None:
    state = enter_lair()
    assert state.combat is not None and state.combat.enemy_hit_points == 6
    assert state.combat.retreat_to == "start"


def test_defeated_enemy_does_not_return() -> None:
    story = make_story()
    state = enter_lair()
    state = state.model_copy(update={"flags": state.flags | {defeated_flag("rat")}, "combat": None})
    again, events = start_if_encounter(state, story, "start")
    assert again.combat is None and events == ()


def test_moving_and_taking_are_blocked_during_combat() -> None:
    state = enter_lair()
    for action in (MOVE_BACK, ProposedAction(action_type="take", target="gem")):
        after, result = apply_action(state, action, make_story())
        assert after == state and result.rejection is not None
        assert result.rejection.reason is RejectionReason.IN_COMBAT


def test_attack_and_flee_outside_combat_are_rejected() -> None:
    for action in (ATTACK, FLEE):
        after, result = apply_action(new_state(), action, make_story())
        assert after == new_state() and not result.ok  # P3: el rechazo no cambia el estado.


def test_victory_clears_combat_and_unlocks_the_node() -> None:
    story = make_story()
    last = fight(enter_lair(seed=3), story, ATTACK)[-1]
    assert last.player.hit_points > 0 and defeated_flag("rat") in last.flags
    taken, result = apply_action(last, ProposedAction(action_type="take", target="gem"), story)
    assert result.ok and "gem" in taken.player.inventory


def test_defeat_moves_the_player_to_the_defeat_ending() -> None:
    story = make_story()
    last = fight(enter_lair(seed=5, hit_points=1), story, ATTACK)[-1]
    assert last.player.hit_points == 0 and story.nodes[last.node_id].is_ending
    assert last.combat is None


def test_story_without_defeat_ending_is_a_typed_error() -> None:
    story = make_story(with_defeat=False)
    state = enter_lair().model_copy(update={"player": new_state(hit_points=1).player})
    with pytest.raises(NoDefeatEndingError):
        fight(state, story, ATTACK)


def test_flee_success_returns_to_the_previous_node() -> None:
    story = make_story()
    last = fight(enter_lair(seed=2), story, FLEE)[-1]
    assert last.combat is None and (last.node_id == "start" or story.nodes[last.node_id].is_ending)


seeds = st.integers(min_value=0, max_value=2**32 - 1)
actions = st.sampled_from([ATTACK, FLEE])


@settings(max_examples=100, deadline=None)
@given(seed=seeds, script=st.lists(actions, max_size=40), hit_points=st.integers(1, 20))
@example(seed=0, script=[ATTACK] * 40, hit_points=1)
def test_p4_hit_points_stay_within_bounds(
    seed: int, script: list[ProposedAction], hit_points: int
) -> None:
    # P4: 0 <= vida <= máximo tras cualquier secuencia de acciones de combate.
    story, state = make_story(), enter_lair(seed, hit_points)
    for action in script:
        state = apply_action(state, action, story)[0]
        assert 0 <= state.player.hit_points <= state.player.max_hit_points
        assert state.combat is None or state.combat.enemy_hit_points >= 0


@settings(max_examples=100, deadline=None)
@given(seed=seeds, script=st.lists(actions, max_size=30))
def test_same_seed_and_actions_give_the_same_game_and_log(
    seed: int, script: list[ProposedAction]
) -> None:
    def play() -> tuple[GameState, list[tuple[str, str]]]:
        story, state = make_story(), enter_lair(seed)
        log: list[tuple[str, str]] = []
        for action in script:
            state, result = apply_action(state, action, story)
            log.extend((e.kind, e.detail) for e in result.events)
        return state, log

    assert play() == play()


@settings(max_examples=100, deadline=None)
@given(seed=seeds, action=actions)
def test_combat_ends_within_a_bounded_number_of_rounds(seed: int, action: ProposedAction) -> None:
    states = fight(enter_lair(seed), make_story(), action)
    assert states[-1].combat is None and len(states) < MAX_ROUNDS


@settings(max_examples=100, deadline=None)
@given(seed=seeds)
def test_a_won_fight_never_leaves_the_player_dead(seed: int) -> None:
    story = make_story()
    last = fight(enter_lair(seed), story, ATTACK)[-1]
    won = defeated_flag("rat") in last.flags
    assert won == (last.player.hit_points > 0)

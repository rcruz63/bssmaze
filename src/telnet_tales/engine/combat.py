"""Combate por turnos resuelto solo por el motor con los dados con semilla (R3, P4).

Ronda: primero el jugador, luego el enemigo si sigue en pie. Ninguna función toca E/S ni el
narrador: devuelven estado nuevo y eventos que otras capas cuentan.
"""

from telnet_tales.engine.actions import (
    ActionResult,
    GameEvent,
    ProposedAction,
    RejectionReason,
    reject,
)
from telnet_tales.engine.combat_tuning import (
    ENEMY_HIT_BASE,
    FLEE_DIFFICULTY,
    PLAYER_ARMOR,
    PLAYER_DAMAGE,
)
from telnet_tales.engine.dice import check
from telnet_tales.engine.models import CombatState, GameState
from telnet_tales.engine.story_models import Encounter, Story

Outcome = tuple[GameState, tuple[GameEvent, ...]]


class NoDefeatEndingError(ValueError):
    """Una historia con combate necesita un final de derrota adonde llevar al jugador."""


def defeated_flag(encounter_id: str) -> str:
    # Un enemigo vencido no vuelve a aparecer al regresar al nodo.
    return f"defeated:{encounter_id}"


def _event(kind: str, *parts: object) -> GameEvent:
    return GameEvent(kind=kind, detail="|".join(map(str, parts)))


def start_if_encounter(state: GameState, story: Story, came_from: str) -> Outcome:
    """Al entrar en un nodo con encuentro sin vencer empieza el combate (R3.1)."""
    node = story.nodes[state.node_id]
    if node.encounter is None or defeated_flag(node.encounter) in state.flags:
        return state, ()
    enemy = story.encounters[node.encounter]
    combat = CombatState(
        encounter_id=enemy.id, enemy_hit_points=enemy.hit_points, retreat_to=came_from
    )
    started = state.model_copy(update={"combat": combat})
    return started, (_event("combat_started", enemy.name, enemy.hit_points),)


def _defeat_node(story: Story) -> str:
    ids = sorted(n.id for n in story.nodes.values() if n.is_ending and n.outcome == "defeat")
    if not ids:
        raise NoDefeatEndingError("story has no defeat ending")
    return ids[0]


def _enemy_attack(state: GameState, enemy: Encounter) -> Outcome:
    result, state = check(state, enemy.attack_bonus, ENEMY_HIT_BASE + PLAYER_ARMOR)
    if not result.success:
        return state, (_event("enemy_miss", enemy.name),)
    hit_points = max(0, state.player.hit_points - enemy.damage)  # P4: nunca por debajo de 0.
    player = state.player.model_copy(update={"hit_points": hit_points})
    return state.model_copy(update={"player": player}), (
        _event("enemy_hit", enemy.name, enemy.damage, hit_points),
    )


def _after_player_acts(state: GameState, story: Story, enemy: Encounter) -> Outcome:
    """El enemigo responde; si el jugador cae a 0 se lleva a la derrota (R3.3)."""
    # Gancho de la caída de portadora (tarea 12): aquí, al inicio de cada ronda y antes de
    # tirar, el motor decidirá con su RNG si cae la línea. Esta función sigue siendo pura.
    state, events = _enemy_attack(state, enemy)
    if state.player.hit_points > 0:
        combat = state.combat
        advanced = combat.model_copy(update={"round": combat.round + 1}) if combat else None
        return state.model_copy(update={"combat": advanced}), events
    lost = state.model_copy(update={"combat": None, "node_id": _defeat_node(story)})
    return lost, (*events, _event("player_defeated", enemy.name))


def _enemy_loses_hit_points(state: GameState, enemy: Encounter, combat: CombatState) -> Outcome:
    left = max(0, combat.enemy_hit_points - PLAYER_DAMAGE)
    hurt = state.model_copy(update={"combat": combat.model_copy(update={"enemy_hit_points": left})})
    return hurt, (_event("player_hit", enemy.name, PLAYER_DAMAGE, left),)


def _victory(state: GameState, enemy: Encounter) -> Outcome:
    flags = state.flags | {defeated_flag(enemy.id)}
    return state.model_copy(update={"combat": None, "flags": flags}), (
        _event("enemy_defeated", enemy.name),
    )


def attack(
    state: GameState, action: ProposedAction, story: Story
) -> tuple[GameState, ActionResult]:
    combat = state.combat
    if combat is None:
        return state, reject(RejectionReason.NOT_AVAILABLE, "Nothing to fight here.")
    enemy = story.encounters[combat.encounter_id]
    result, state = check(state, state.player.stats.brawn, enemy.defense)
    state = state.model_copy(update={"turn": state.turn + 1})
    if not result.success:
        state, events = _after_player_acts(state, story, enemy)
        return state, ActionResult(ok=True, events=(_event("player_miss", enemy.name), *events))
    state, hit = _enemy_loses_hit_points(state, enemy, combat)
    if state.combat is not None and state.combat.enemy_hit_points == 0:
        state, won = _victory(state, enemy)
        return state, ActionResult(ok=True, events=(*hit, *won))
    state, events = _after_player_acts(state, story, enemy)
    return state, ActionResult(ok=True, events=(*hit, *events))


def flee(state: GameState, action: ProposedAction, story: Story) -> tuple[GameState, ActionResult]:
    combat = state.combat
    if combat is None:
        return state, reject(RejectionReason.NOT_AVAILABLE, "Nothing to flee from.")
    enemy = story.encounters[combat.encounter_id]
    result, state = check(state, state.player.stats.luck, FLEE_DIFFICULTY)
    state = state.model_copy(update={"turn": state.turn + 1})
    if result.success:
        away = state.model_copy(update={"combat": None, "node_id": combat.retreat_to})
        return away, ActionResult(ok=True, events=(_event("fled", enemy.name),))
    state, events = _after_player_acts(state, story, enemy)
    return state, ActionResult(ok=True, events=(_event("flee_failed", enemy.name), *events))

"""Reglas puras: mover, mirar, coger e inventario (R1.5). Devuelven estado nuevo."""

from collections.abc import Callable

from telnet_tales.engine import carrier, combat, riddles
from telnet_tales.engine.actions import (
    ActionResult,
    GameEvent,
    ProposedAction,
    RejectionReason,
    reject,
)
from telnet_tales.engine.models import MAX_INVENTORY, GameState
from telnet_tales.engine.reveal import visible_exits
from telnet_tales.engine.story_models import Exit, Requirement, Story, StoryNode

Handler = Callable[[GameState, ProposedAction, Story], tuple[GameState, ActionResult]]


def normalize(text: str) -> str:
    return "_".join(text.lower().split())


def taken_flag(item_id: str) -> str:
    # Un objeto recogido no reaparece en el nodo aunque el jugador lo gaste después.
    return f"taken:{item_id}"


def requirement_met(state: GameState, requirement: Requirement | None) -> bool:
    if requirement is None:
        return True
    if requirement.item is not None:
        return requirement.item in state.player.inventory
    stats = state.player.stats.model_dump()
    return bool(requirement.stat and stats[requirement.stat] >= requirement.minimum)


def visible_items(state: GameState, node: StoryNode) -> tuple[str, ...]:
    return tuple(item for item in node.items if taken_flag(item) not in state.flags)


def _accept(state: GameState, *events: GameEvent) -> tuple[GameState, ActionResult]:
    return state, ActionResult(ok=True, events=events)


def _find_exit(state: GameState, node: StoryNode, target: str) -> Exit | None:
    wanted = normalize(target)
    return next((e for e in visible_exits(state, node) if normalize(e.label) == wanted), None)


def _move(state: GameState, action: ProposedAction, story: Story) -> tuple[GameState, ActionResult]:
    node = story.nodes[state.node_id]
    chosen = _find_exit(state, node, action.target or "")
    if chosen is None:
        return state, reject(RejectionReason.NO_SUCH_EXIT, "No such way out.")
    if not requirement_met(state, chosen.requirement):
        return state, reject(RejectionReason.REQUIREMENT_NOT_MET, "Something blocks the way.")
    seen = state.visited | {state.node_id, chosen.target_id}
    moved = state.model_copy(
        update={"node_id": chosen.target_id, "turn": state.turn + 1, "visited": seen}
    )
    entered, fight = combat.start_if_encounter(moved, story, state.node_id)
    return _accept(entered, GameEvent(kind="moved", detail=chosen.target_id), *fight)


def _take(state: GameState, action: ProposedAction, story: Story) -> tuple[GameState, ActionResult]:
    wanted = normalize(action.target or "")
    present = visible_items(state, story.nodes[state.node_id])
    if wanted not in present:
        if wanted in state.player.inventory:
            # Distinguir "ya lo llevas" de "no está": evita confundir al jugador (playtest).
            return state, reject(RejectionReason.ALREADY_CARRIED, "Already carried.", wanted)
        return state, reject(RejectionReason.ITEM_NOT_HERE, "Nothing like that here.")
    if len(state.player.inventory) >= MAX_INVENTORY:
        return state, reject(RejectionReason.INVENTORY_FULL, "Your pack is full.")
    player = state.player.model_copy(update={"inventory": (*state.player.inventory, wanted)})
    flags = state.flags | {taken_flag(wanted)}
    taken = state.model_copy(update={"player": player, "flags": flags, "turn": state.turn + 1})
    return _accept(taken, GameEvent(kind="took", detail=wanted))


def _look(state: GameState, action: ProposedAction, story: Story) -> tuple[GameState, ActionResult]:
    return _accept(state, GameEvent(kind="looked", detail=state.node_id))


def _inventory(
    state: GameState, action: ProposedAction, story: Story
) -> tuple[GameState, ActionResult]:
    return _accept(state, GameEvent(kind="inventory", detail=",".join(state.player.inventory)))


def _session_only(
    state: GameState, action: ProposedAction, story: Story
) -> tuple[GameState, ActionResult]:
    # `help` y `quit` los atiende la sesión; el motor solo los acepta sin tocar el estado.
    return _accept(state, GameEvent(kind=action.action_type))


def _unavailable(
    state: GameState, action: ProposedAction, story: Story
) -> tuple[GameState, ActionResult]:
    # `use` no tiene objetos que usar todavía; el diseño no lo exige en esta tarea.
    return state, reject(RejectionReason.NOT_AVAILABLE, "You cannot do that yet.")


NEEDS_TARGET = frozenset({"move", "take", "answer"})

HANDLERS: dict[str, Handler] = {
    "move": _move,
    "take": _take,
    "look": _look,
    "inventory": _inventory,
    "help": _session_only,
    "quit": _session_only,
    "attack": combat.attack,
    "flee": combat.flee,
    "answer": riddles.answer,
    "search": riddles.search,
    "hint": riddles.hint,
}
BLOCKED_IN_COMBAT = frozenset(
    {"move", "take", "use", "answer", "search"}
)  # En plena pelea solo se ataca o se huye.


ROUND_ACTIONS = frozenset({"attack", "flee"})  # Cada una abre una ronda de combate.


def _drop_if_due(
    state: GameState, action: ProposedAction, drop_chance: float | None, force_drop: bool
) -> tuple[GameState, ActionResult | None]:
    """Al inicio de la ronda decide la caída; si cae, la ronda NO se juega (R9.1, R9.4)."""
    combat_state = state.combat
    if combat_state is None or action.action_type not in ROUND_ACTIONS:
        return state, None
    if drop_chance is None and not force_drop:
        return state, None  # Caída desactivada: no se gasta ninguna tirada.
    dropped, state = carrier.decide_drop(state, drop_chance or 0.0, force_drop)
    if not dropped:
        return state, None
    event = GameEvent(kind="carrier_dropped", detail=str(combat_state.round))
    return state, ActionResult(ok=True, events=(event,))


def apply_action(
    state: GameState,
    action: ProposedAction,
    story: Story,
    drop_chance: float | None = None,
    force_drop: bool = False,
) -> tuple[GameState, ActionResult]:
    """Valida y aplica una acción; si se rechaza, el estado devuelto es el mismo (P3)."""
    if story.nodes[state.node_id].is_ending:
        return state, reject(RejectionReason.GAME_OVER, "The line is dead.")
    if state.combat is not None and action.action_type in BLOCKED_IN_COMBAT:
        return state, reject(RejectionReason.IN_COMBAT, "Not now! Something wants you dead.")
    if action.action_type in NEEDS_TARGET and not action.target:
        return state, reject(RejectionReason.MISSING_TARGET, "Do that to what?")
    state, dropped = _drop_if_due(state, action, drop_chance, force_drop)
    if dropped is not None:
        return state, dropped
    return HANDLERS.get(action.action_type, _unavailable)(state, action, story)

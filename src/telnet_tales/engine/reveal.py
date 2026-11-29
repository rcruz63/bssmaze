"""Salidas ocultas: qué se lista y qué se revela (el motor decide, el narrador solo cuenta)."""

from telnet_tales.engine.models import GameState
from telnet_tales.engine.story_models import Exit, StoryNode


def exit_key(node_id: str, label: str) -> str:
    # Una clave por nodo y etiqueta: dos salas pueden tener una salida con el mismo nombre.
    return f"{node_id}:{label}"


def is_listed(state: GameState, node: StoryNode, exit_: Exit) -> bool:
    return not exit_.hidden or exit_key(node.id, exit_.label) in state.revealed_exits


def visible_exits(state: GameState, node: StoryNode) -> tuple[Exit, ...]:
    """Una salida oculta ni se lista ni se puede usar hasta que se revela (nunca se filtra)."""
    return tuple(exit_ for exit_ in node.exits if is_listed(state, node, exit_))


def is_revealed(state: GameState, node: StoryNode, label: str) -> bool:
    return exit_key(node.id, label) in state.revealed_exits


def reveal(state: GameState, node: StoryNode, label: str) -> GameState:
    return state.model_copy(
        update={"revealed_exits": state.revealed_exits | {exit_key(node.id, label)}}
    )

"""Acertijos, búsqueda y pistas: descubrir salidas ocultas sin que el LLM decida nada (P7)."""

from telnet_tales.engine.actions import (
    ActionResult,
    GameEvent,
    ProposedAction,
    RejectionReason,
    reject,
)
from telnet_tales.engine.models import GameState
from telnet_tales.engine.reveal import is_revealed, reveal
from telnet_tales.engine.story_models import Riddle, Story, StoryNode

MAX_HINTS_PER_CALL = 3  # Tope de pistas por llamada: el acertijo debe seguir siendo un acertijo.
ARTICLES = frozenset({"a", "an", "the"})
Outcome = tuple[GameState, ActionResult]


def normalize_answer(text: str) -> str:
    """Minúsculas, sin puntuación ni artículos; nunca lanza y es idempotente."""
    # Todo lo que no es letra o dígito separa palabras, así "key-board!" y "key board" coinciden.
    spaced = "".join(char if char.isalnum() else " " for char in text.casefold())
    return " ".join(word for word in spaced.split() if word not in ARTICLES)


def is_correct(riddle: Riddle, given: str) -> bool:
    wanted = normalize_answer(given)
    return bool(wanted) and wanted in {normalize_answer(answer) for answer in riddle.answers}


def count_flags(state: GameState, prefix: str) -> int:
    return sum(1 for flag in state.flags if flag.startswith(prefix))


def _done(state: GameState, *events: GameEvent, turns: int = 1) -> Outcome:
    moved = state.model_copy(update={"turn": state.turn + turns})
    return moved, ActionResult(ok=True, events=events)


def _wrong(state: GameState, node: StoryNode, riddle: Riddle) -> Outcome:
    prefix = f"riddle_miss:{node.id}:"
    misses = count_flags(state, prefix) + 1
    flagged = state.model_copy(update={"flags": state.flags | {f"{prefix}{misses}"}})
    events = [
        GameEvent(
            kind="riddle_wrong",
            detail=riddle.wrong_reply_pool[misses % len(riddle.wrong_reply_pool)],
        )
    ]
    if misses % riddle.attempts == 0 and node.hints:
        events.append(
            GameEvent(kind="hint", detail=node.hints[0])
        )  # Pista gratis, sin gastar tope.
    return _done(flagged, *events)


def answer(state: GameState, action: ProposedAction, story: Story) -> Outcome:
    node = story.nodes[state.node_id]
    riddle = node.riddle
    if riddle is None or is_revealed(state, node, riddle.reveals):
        return state, reject(RejectionReason.NO_RIDDLE, "Nobody is asking.")
    if not is_correct(riddle, action.target or ""):
        return _wrong(state, node, riddle)
    solved = reveal(state, node, riddle.reveals)
    return _done(
        solved, GameEvent(kind="riddle_solved", detail=f"{riddle.success_line}|{riddle.reveals}")
    )


def search(state: GameState, action: ProposedAction, story: Story) -> Outcome:
    node = story.nodes[state.node_id]
    spot = node.search
    if spot is None:
        return _done(state, GameEvent(kind="search_nothing"))
    if is_revealed(state, node, spot.reveals):
        return _done(state, GameEvent(kind="search_nothing", detail=spot.nothing_line))
    found = reveal(state, node, spot.reveals)
    return _done(found, GameEvent(kind="search_found", detail=f"{spot.found_line}|{spot.reveals}"))


def hint(state: GameState, action: ProposedAction, story: Story) -> Outcome:
    node = story.nodes[state.node_id]
    if not node.hints:
        return state, reject(RejectionReason.NOTHING_TO_HINT, "No hints here.")
    if state.hints_used >= MAX_HINTS_PER_CALL:
        return state, reject(RejectionReason.HINTS_EXHAUSTED, "No hints left.")
    prefix = f"hint:{node.id}:"
    level = count_flags(state, prefix)
    flags = state.flags | {f"{prefix}{level}"} if level < len(node.hints) else state.flags
    spent = state.model_copy(update={"flags": flags, "hints_used": state.hints_used + 1})
    text = node.hints[min(level, len(node.hints) - 1)]
    return _done(spent, GameEvent(kind="hint", detail=text), turns=0)

"""Eventos de acertijo, búsqueda y pista del motor a líneas de pantalla (textos en el catálogo)."""

from itertools import chain

from telnet_tales.engine.actions import GameEvent
from telnet_tales.render.i18n import Locale
from telnet_tales.render.pipeline import Block, Text
from telnet_tales.render.theme import Role
from telnet_tales.server.reply import line

PUZZLE_KINDS = frozenset(
    {"riddle_wrong", "riddle_solved", "search_found", "search_nothing", "hint"}
)  # Cada uno es un resultado corto: la sala no se repite.
REVEAL_KINDS = frozenset({"riddle_solved", "search_found"})


def story_line(text: str, role: Role = Role.BODY) -> Block:
    # El texto gracioso viene de la historia (inglés por diseño), no del catálogo.
    return Text(role=role, text=text)


def reveal_blocks(event: GameEvent, locale: Locale) -> tuple[Block, ...]:
    text, _, label = event.detail.rpartition("|")
    return (story_line(text, Role.SYSTEM), line("puzzle.revealed", locale, Role.TITLE, exit=label))


def event_blocks(event: GameEvent, locale: Locale) -> tuple[Block, ...]:
    if event.kind in REVEAL_KINDS:
        return reveal_blocks(event, locale)
    if event.kind == "hint":
        return (line("puzzle.hint", locale, Role.SYSTEM, text=event.detail),)
    if event.kind == "search_nothing":
        return (
            story_line(event.detail) if event.detail else line("puzzle.search_nothing", locale),
        )
    return (story_line(event.detail),)


def puzzle_blocks(events: tuple[GameEvent, ...], locale: Locale) -> tuple[Block, ...]:
    kept = [event for event in events if event.kind in PUZZLE_KINDS]
    return tuple(chain.from_iterable(event_blocks(event, locale) for event in kept))

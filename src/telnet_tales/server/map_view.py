"""Orden `map`: dibuja en ASCII solo las salas pisadas, sin salidas ocultas (vista de lectura)."""

from itertools import chain

from telnet_tales.engine.models import GameState
from telnet_tales.engine.reveal import visible_exits
from telnet_tales.engine.story_models import MapSpot, Story
from telnet_tales.render.i18n import Locale, translate
from telnet_tales.render.pipeline import Block, Box
from telnet_tales.render.theme import Role

MAP_COMMAND = "map"
CELL_WIDTH = 12  # "[" + rótulo de hasta 10 columnas + "]".
GAP = "---"
Cell = tuple[int, int]


def is_map(text: str) -> bool:
    return text.strip().lower() == MAP_COMMAND


def known_rooms(state: GameState, story: Story) -> dict[str, MapSpot]:
    spots = {
        i: story.nodes[i].map_spot for i in state.visited | {state.node_id} if i in story.nodes
    }
    return {i: spot for i, spot in spots.items() if spot is not None}


def room_links(state: GameState, story: Story, room_id: str) -> list[tuple[str, str]]:
    # Solo salidas que el motor ya muestra al jugador: una salida oculta sin revelar no se dibuja.
    return [(room_id, e.target_id) for e in visible_exits(state, story.nodes[room_id])]


def listed_links(
    state: GameState, story: Story, rooms: dict[str, MapSpot]
) -> list[tuple[str, str]]:
    return list(chain.from_iterable(room_links(state, story, room_id) for room_id in rooms))


def cell_text(label: str, mark: str) -> str:
    left, right = ("<", ">") if mark == "here" else ("[", "]")
    return f"{left}{label.center(CELL_WIDTH - 2)}{right}"


def adjacent(first: MapSpot, second: MapSpot) -> bool:
    return abs(first.x - second.x) + abs(first.y - second.y) == 1


def build_cells(state: GameState, story: Story) -> tuple[dict[Cell, str], set[frozenset[Cell]]]:
    rooms = known_rooms(state, story)
    cells = {
        (spot.x, spot.y): cell_text(spot.label, "here" if i == state.node_id else "seen")
        for i, spot in rooms.items()
    }
    links: set[frozenset[Cell]] = set()
    for source, target_id in listed_links(state, story, rooms):
        target = story.nodes[target_id].map_spot
        if target is None or not adjacent(rooms[source], target):
            continue
        cells.setdefault((target.x, target.y), cell_text("?", "unknown"))
        links.add(frozenset({(rooms[source].x, rooms[source].y), (target.x, target.y)}))
    return cells, links


def draw_row(y: int, width: int, cells: dict[Cell, str], links: set[frozenset[Cell]]) -> str:
    blank = " " * CELL_WIDTH
    parts = [
        cells.get((x, y), blank) + (GAP if frozenset({(x, y), (x + 1, y)}) in links else "   ")
        for x in range(width)
    ]
    return "".join(parts).rstrip()


def draw_bridge(y: int, width: int, links: set[frozenset[Cell]]) -> str:
    pitch = CELL_WIDTH + len(GAP)
    parts = [
        ("|" if frozenset({(x, y), (x, y + 1)}) in links else " ")
        .rjust(CELL_WIDTH // 2 + 1)
        .ljust(pitch)
        for x in range(width)
    ]
    return "".join(parts).rstrip()


def map_lines(state: GameState, story: Story) -> list[str]:
    cells, links = build_cells(state, story)
    width = max(x for x, _ in cells) + 1
    height = max(y for _, y in cells) + 1
    rows = [draw_row(y, width, cells, links) for y in range(height)]
    bridges = [draw_bridge(y, width, links) for y in range(height - 1)]
    interleaved = chain.from_iterable(zip(rows, [*bridges, ""], strict=True))
    return squeeze_blanks(list(interleaved)[:-1])


def squeeze_blanks(lines: list[str]) -> list[str]:
    """Quita las filas vacías de los bordes y deja una sola entre zonas lejanas."""
    kept = [line for index, line in enumerate(lines) if line or (index and lines[index - 1])]
    return "\n".join(kept).strip("\n").split("\n")


def map_blocks(state: GameState, story: Story, locale: Locale) -> tuple[Block, ...]:
    art = "\n".join(map_lines(state, story))
    legend = translate("map.legend", locale)
    return (Box(role=Role.SYSTEM, text=f"{art}\n\n{legend}", title=translate("map.title", locale)),)

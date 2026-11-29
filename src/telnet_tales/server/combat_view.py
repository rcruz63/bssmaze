"""Eventos de combate del motor a líneas de pantalla (los textos viven en el catálogo i18n)."""

from telnet_tales.engine.actions import GameEvent
from telnet_tales.render.i18n import Locale
from telnet_tales.render.pipeline import Block
from telnet_tales.render.theme import Role
from telnet_tales.server.reply import line

# Por cada tipo de evento: nombres de los campos de `detail` (separados por `|`) y el rol.
EVENT_FIELDS: dict[str, tuple[tuple[str, ...], Role]] = {
    "combat_started": (("name", "enemy_hp"), Role.DANGER),
    "player_hit": (("name", "damage", "enemy_hp"), Role.BODY),
    "player_miss": (("name",), Role.BODY),
    "enemy_hit": (("name", "damage", "hp"), Role.DANGER),
    "enemy_miss": (("name",), Role.BODY),
    "enemy_defeated": (("name",), Role.SYSTEM),
    "fled": (("name",), Role.SYSTEM),
    "flee_failed": (("name",), Role.DANGER),
    "player_defeated": (("name",), Role.DANGER),
}
ROUND_KINDS = frozenset(EVENT_FIELDS) - {"combat_started"}  # Lo que ocurre dentro de una ronda.


def event_block(event: GameEvent, locale: Locale) -> Block | None:
    fields = EVENT_FIELDS.get(event.kind)
    if fields is None:
        return None
    names, role = fields
    params = dict(zip(names, event.detail.split("|"), strict=False))
    return line(f"combat.{event.kind}", locale, role, **params)


def combat_blocks(events: tuple[GameEvent, ...], locale: Locale) -> tuple[Block, ...]:
    blocks = (event_block(event, locale) for event in events)
    return tuple(block for block in blocks if block is not None)


def is_round(events: tuple[GameEvent, ...]) -> bool:
    return any(event.kind in ROUND_KINDS for event in events)

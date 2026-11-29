"""Caída de portadora en la fachada: mensajes en ficción y cierre de la llamada (R9.2, R9.3).

El motor decide (`engine/carrier.py`) y `take_turn` ya guardó el estado, con el combate y el
contador de tiradas tal cual. Aquí solo se pinta la caída y se cierra la sesión sin token.
"""

from telnet_tales.engine.actions import ActionResult
from telnet_tales.engine.models import GameState
from telnet_tales.render.i18n import Locale
from telnet_tales.render.pipeline import Block
from telnet_tales.render.theme import Role
from telnet_tales.server.context import SessionContext
from telnet_tales.server.reply import hang_up, line, reply
from telnet_tales.server.schema import CommandResponse
from telnet_tales.server.token import TokenPayload


def is_drop(result: ActionResult) -> bool:
    return any(event.kind == "carrier_dropped" for event in result.events)


def drop_response(ctx: SessionContext, payload: TokenPayload) -> CommandResponse:
    """Sin token y con `ending`: el adaptador Telnet cierra el socket y la web se desconecta."""
    locale = payload.locale
    blocks = (
        line("carrier.noise", locale, Role.DANGER),
        line("carrier.escape", locale, Role.DANGER),
        line("carrier.quip", locale, Role.SYSTEM),
        *hang_up(locale),
    )
    response = reply(ctx, payload, blocks, ending=True)
    return response.model_copy(update={"carrier_dropped": True})


def restored_blocks(state: GameState, ctx: SessionContext, locale: Locale) -> tuple[Block, ...]:
    """Al retomar dentro de un combate se avisa de la ronda y del enemigo que sigue esperando."""
    combat = state.combat
    if combat is None:
        return ()
    enemy = ctx.story.encounters[combat.encounter_id]
    restored = line(
        "carrier.restored",
        locale,
        Role.SYSTEM,
        name=enemy.name,
        enemy_hp=combat.enemy_hit_points,
        round=combat.round,
    )
    return (restored,)

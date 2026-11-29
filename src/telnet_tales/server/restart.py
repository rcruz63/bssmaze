"""Orden `/restart`: borra el guardado del alias y empieza una partida nueva (playtest)."""

from telnet_tales.render.theme import Role
from telnet_tales.server.context import SessionContext
from telnet_tales.server.game import describe, load_or_start, narrate_state, status_line
from telnet_tales.server.reply import line, reply
from telnet_tales.server.schema import CommandResponse
from telnet_tales.server.state import StateStore
from telnet_tales.server.token import TokenPayload

RESTART_COMMAND = "/restart"


def is_restart(text: str) -> bool:
    return text.strip().lower() == RESTART_COMMAND


async def restart_game(
    store: StateStore, ctx: SessionContext, payload: TokenPayload
) -> CommandResponse:
    """Vive en la fachada para que Telnet y web la hereden; los turnos usados no se reinician."""
    handle = payload.handle or ""
    store.delete(handle)  # Idempotente: borrar sin guardado no falla.
    state, _ = load_or_start(store, ctx, handle)
    intro = line("restart.done", payload.locale, Role.SYSTEM, handle=handle)
    scene = describe(state, ctx, await narrate_state(state, ctx))
    left = ctx.call_limit - payload.turns_used
    blocks = (intro, *scene, status_line(state, payload.locale, left))
    return reply(ctx, payload.model_copy(update={"phase": "playing"}), blocks)

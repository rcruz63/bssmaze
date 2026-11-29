"""Fachada de sesión: `handle_command(store, request, context) -> response` (R8.1, R7.9).

Sin estado entre llamadas: el token lleva la fase y los contadores; la partida está en el
`StateStore`. Telnet local y Lambda solo mueven bytes alrededor de esta función (ADR 0008).
"""

from telnet_tales.render.pipeline import Block
from telnet_tales.render.theme import Role
from telnet_tales.server import phases, screens
from telnet_tales.server.auth import authenticate
from telnet_tales.server.context import SessionContext
from telnet_tales.server.game import load_or_start
from telnet_tales.server.map_view import is_map, map_blocks
from telnet_tales.server.play import take_turn
from telnet_tales.server.reply import line, reply
from telnet_tales.server.restart import is_restart, restart_game
from telnet_tales.server.schema import CommandRequest, CommandResponse
from telnet_tales.server.settings import apply_setting
from telnet_tales.server.state import StateStore
from telnet_tales.server.token import TokenPayload, verify_token


def handle_login(
    store: StateStore, request: CommandRequest, ctx: SessionContext
) -> CommandResponse:
    if request.user is None and request.password is None:
        return reply(ctx, None, screens.login_screen("en"))  # Solo la pantalla: sin token.
    result = authenticate(
        store, ctx.auth, ctx.client_id, (request.user, request.password), ctx.now()
    )
    if result == "ok":
        return reply(ctx, TokenPayload(exp=0.0), screens.handle_prompt("en"))
    key = "login.busy" if result == "locked" else "login.denied"
    return reply(ctx, None, (line(key, "en", Role.DANGER),), error=result)


def setting_blocks(before: TokenPayload, after: TokenPayload) -> tuple[Block, ...]:
    done = line("settings.changed", after.locale, Role.SYSTEM)
    if after.locale == before.locale:
        return (done,)
    return (
        done,
        line("settings.locale_note", after.locale, Role.SYSTEM),
    )  # Avisa: la historia no se traduce.


DEV_DROP_COMMAND = "/drop"  # Solo con `ctx.dev_mode` (TELNET_TALES_DEV=1): probar la caída a mano.


async def playing_command(
    store: StateStore, ctx: SessionContext, payload: TokenPayload, text: str
) -> CommandResponse | None:
    """Órdenes de la sesión que no son turnos de juego; `None` si el texto va al motor."""
    if payload.handle and is_restart(text):
        return await restart_game(store, ctx, payload)
    if payload.phase != "playing":
        return None
    if ctx.dev_mode and text.strip().lower() == DEV_DROP_COMMAND:
        return await take_turn(store, ctx, payload, "attack", force_drop=True)
    if is_map(text):
        # Solo lectura: no gasta turno ni toca el estado; el mapa sale del estado del motor.
        state, _ = load_or_start(store, ctx, payload.handle or "")
        return reply(ctx, payload, map_blocks(state, ctx.story, payload.locale))
    return None


async def dispatch(
    store: StateStore, ctx: SessionContext, payload: TokenPayload, text: str
) -> CommandResponse:
    special = await playing_command(store, ctx, payload, text)
    if special is not None:
        return special
    changed = apply_setting(payload, text)
    if changed is not None:
        return reply(ctx, changed, setting_blocks(payload, changed))
    if payload.phase == "handle":
        return phases.choose_handle(ctx, payload, text)
    if payload.phase == "menu":
        return await phases.choose_door(store, ctx, payload, text)
    return await take_turn(store, ctx, payload, text)


async def handle_command(
    store: StateStore, request: CommandRequest, ctx: SessionContext
) -> CommandResponse:
    if request.action == "login":
        return handle_login(store, request, ctx)
    payload = verify_token(ctx.auth.secret, request.token or "", ctx.now())
    if payload is None:
        return reply(ctx, None, (line("session.expired", "en", Role.DANGER),), error="bad_token")
    return await dispatch(store, ctx, payload, request.text)

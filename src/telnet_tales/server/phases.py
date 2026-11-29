"""Fases previas al juego: alias y menú de juegos puerta (R8.1)."""

from telnet_tales.render.i18n import Locale
from telnet_tales.render.theme import Role
from telnet_tales.server import screens
from telnet_tales.server.context import SessionContext
from telnet_tales.server.game import describe, load_or_start, narrate_state
from telnet_tales.server.reply import hang_up, line, reply
from telnet_tales.server.saves import is_valid_handle
from telnet_tales.server.schema import CommandResponse
from telnet_tales.server.state import StateStore
from telnet_tales.server.token import TokenPayload

PLAY_CHOICES = frozenset({"1", "play"})
QUIT_CHOICES = frozenset({"q", "quit"})


def choose_handle(ctx: SessionContext, payload: TokenPayload, text: str) -> CommandResponse:
    handle = text.strip()
    if not is_valid_handle(handle):
        invalid = (line("login.handle_invalid", payload.locale, Role.DANGER),)
        return reply(ctx, payload, (*invalid, line("login.handle_prompt", payload.locale)))
    moved = payload.model_copy(update={"handle": handle, "phase": "menu"})
    return reply(ctx, moved, screens.welcome(payload.locale))


async def start_game(
    store: StateStore, ctx: SessionContext, payload: TokenPayload, locale: Locale
) -> CommandResponse:
    handle = payload.handle or ""
    state, resumed = load_or_start(store, ctx, handle)
    key = "game.resumed" if resumed else "game.new"
    intro = line(key, locale, Role.SYSTEM, handle=handle)
    scene = describe(state, ctx, await narrate_state(state, ctx))
    return reply(ctx, payload.model_copy(update={"phase": "playing"}), (intro, *scene))


async def choose_door(
    store: StateStore, ctx: SessionContext, payload: TokenPayload, text: str
) -> CommandResponse:
    choice = text.strip().lower()
    if choice in PLAY_CHOICES:
        return await start_game(store, ctx, payload, payload.locale)
    if choice in QUIT_CHOICES:
        return reply(ctx, payload, hang_up(payload.locale), ending=True)
    invalid = (line("menu.invalid", payload.locale, Role.DANGER),)
    return reply(ctx, payload, (*invalid, *screens.menu(payload.locale)))

"""Fases previas al juego: alias y menú de juegos puerta (R8.1)."""

from telnet_tales.render.i18n import Locale
from telnet_tales.render.theme import Role
from telnet_tales.server import screens
from telnet_tales.server.carrier_drop import restored_blocks
from telnet_tales.server.context import SessionContext
from telnet_tales.server.game import describe, fresh_call, load_or_start, narrate_state
from telnet_tales.server.handle_rules import HELP_WORDS, handle_problem
from telnet_tales.server.reply import hang_up, line, reply
from telnet_tales.server.schema import CommandResponse
from telnet_tales.server.state import StateStore
from telnet_tales.server.token import TokenPayload

PLAY_CHOICES = frozenset({"1", "play"})
QUIT_CHOICES = frozenset({"q", "quit"})


def choose_handle(ctx: SessionContext, payload: TokenPayload, text: str) -> CommandResponse:
    problem = handle_problem(text)
    if problem is not None:
        # Sin cambio de estado: se devuelve el mismo token y se vuelve a preguntar.
        return reply(ctx, payload, screens.handle_retry(payload.locale, problem))
    moved = payload.model_copy(update={"handle": text.strip(), "phase": "menu"})
    return reply(ctx, moved, screens.welcome(payload.locale, ctx.new_seed()))


async def start_game(
    store: StateStore, ctx: SessionContext, payload: TokenPayload, locale: Locale
) -> CommandResponse:
    handle = payload.handle or ""
    state, resumed = load_or_start(store, ctx, handle)
    state = fresh_call(store, handle, state)
    key = "game.resumed" if resumed else "game.new"
    intro = line(key, locale, Role.SYSTEM, handle=handle)
    scene = describe(state, ctx, await narrate_state(state, ctx))
    hint = line("game.hint", locale, Role.SYSTEM)
    return reply(
        ctx,
        payload.model_copy(update={"phase": "playing"}),
        (intro, hint, *scene, *restored_blocks(state, ctx, locale)),
    )


async def choose_door(
    store: StateStore, ctx: SessionContext, payload: TokenPayload, text: str
) -> CommandResponse:
    choice = text.strip().lower()
    if choice in PLAY_CHOICES:
        return await start_game(store, ctx, payload, payload.locale)
    if choice in QUIT_CHOICES:
        return reply(ctx, payload, hang_up(payload.locale), ending=True)
    key = "menu.help" if choice in HELP_WORDS else "menu.invalid"
    role = Role.SYSTEM if choice in HELP_WORDS else Role.DANGER
    return reply(ctx, payload, (line(key, payload.locale, role), *screens.menu(payload.locale)))

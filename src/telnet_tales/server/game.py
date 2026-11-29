"""Partida nueva o retomada y vistas del turno (sin reglas: las pone el motor)."""

from telnet_tales.engine.models import GameState, Player, Stats
from telnet_tales.engine.story_models import Story
from telnet_tales.narrator.context import build_context
from telnet_tales.render.i18n import Locale
from telnet_tales.render.pipeline import Block, Text
from telnet_tales.render.theme import Role
from telnet_tales.server.context import SessionContext
from telnet_tales.server.reply import line
from telnet_tales.server.saves import SaveGame
from telnet_tales.server.state import StateStore

START_HIT_POINTS = 20  # Vida máxima del diseño de juego.
START_MODIFIER = 2  # Reparto fijo (2/2/2) hasta que exista la creación de personaje.


def new_game(handle: str, story: Story, seed: int) -> GameState:
    stats = Stats(wits=START_MODIFIER, brawn=START_MODIFIER, luck=START_MODIFIER)
    player = Player(
        handle=handle, hit_points=START_HIT_POINTS, max_hit_points=START_HIT_POINTS, stats=stats
    )
    return GameState(seed=seed, player=player, node_id=story.start)


def load_or_start(store: StateStore, ctx: SessionContext, handle: str) -> tuple[GameState, bool]:
    """Retoma el guardado si sigue vivo; si no existe o quedó en un final, empieza de nuevo."""
    saved = store.load(handle)
    if saved is not None and not ctx.story.nodes[saved.state.node_id].is_ending:
        return saved.state, True
    state = new_game(handle, ctx.story, ctx.new_seed())
    store.save(handle, SaveGame(state=state))
    return state, False


def fresh_call(store: StateStore, handle: str, state: GameState) -> GameState:
    """Cada llamada nueva recupera las pistas (tope por llamada); lo descubierto se conserva."""
    if state.hints_used == 0:
        return state
    renewed = state.model_copy(update={"hints_used": 0})
    store.save(handle, SaveGame(state=renewed))
    return renewed


def narration_blocks(narration: str, title: str) -> tuple[Block, ...]:
    """El título del nodo se pinta como título; el resto como cuerpo."""
    lines = narration.split("\n")
    return tuple(Text(role=Role.TITLE if text == title else Role.BODY, text=text) for text in lines)


def describe(state: GameState, ctx: SessionContext, narration: str) -> tuple[Block, ...]:
    return narration_blocks(narration, ctx.story.nodes[state.node_id].title)


def status_line(state: GameState, locale: Locale, turns_left: int) -> Block:
    player = state.player
    return line(
        "status.line",
        locale,
        Role.SYSTEM,
        hit_points=player.hit_points,
        max_hit_points=player.max_hit_points,
        turns_left=max(turns_left, 0),
    )


async def narrate_state(state: GameState, ctx: SessionContext) -> str:
    return await ctx.narrator.narrate(build_context(state, ctx.story))

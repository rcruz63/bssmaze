"""Un turno de juego: interpretar, validar con el motor, guardar y narrar (R8.2, R5)."""

from dataclasses import replace

from telnet_tales.engine.actions import ActionResult
from telnet_tales.engine.models import GameState
from telnet_tales.engine.rules import apply_action
from telnet_tales.narrator.context import build_context
from telnet_tales.narrator.turn import TurnNarrator
from telnet_tales.render.i18n import Locale
from telnet_tales.render.pipeline import Block, Text
from telnet_tales.render.theme import Role
from telnet_tales.server import screens
from telnet_tales.server.carrier_drop import drop_response, is_drop
from telnet_tales.server.combat_view import combat_blocks, is_round
from telnet_tales.server.context import SessionContext
from telnet_tales.server.game import describe, load_or_start, status_line
from telnet_tales.server.puzzle_view import PUZZLE_KINDS, puzzle_blocks
from telnet_tales.server.reply import hang_up, line, reply
from telnet_tales.server.saves import SaveGame
from telnet_tales.server.schema import CommandResponse
from telnet_tales.server.state import StateStore
from telnet_tales.server.token import TokenPayload

BLANK = Text(role=Role.BODY, text="")  # Separa la narración de la línea de estado.


SHORT_RESULTS = frozenset({"took", "inventory"})  # Solo cuentan su resultado; la sala no se repite.


def short_result(result: ActionResult, locale: Locale) -> Block:
    event = result.events[-1]
    names = [name.replace("_", " ") for name in event.detail.split(",") if name]
    if event.kind == "took":
        return line("turn.took", locale, item=", ".join(names))
    key = "turn.carry" if names else "turn.carry_nothing"
    return line(key, locale, items=", ".join(names))


def fixed_blocks(result: ActionResult, locale: Locale) -> tuple[Block, ...] | None:
    """Respuestas que no repiten la sala; `None` si hay que narrar el nodo."""
    kinds = {event.kind for event in result.events}
    if "help" in kinds:
        return screens.help_screen(locale)
    if "quit" in kinds:
        return ()  # Colgar solo muestra NO CARRIER: repetir la sala sería ruido.
    if is_round(result.events):
        return combat_blocks(result.events, locale)  # La sala no se repite entre rondas.
    if kinds & PUZZLE_KINDS:
        return puzzle_blocks(result.events, locale)
    return (short_result(result, locale),) if kinds & SHORT_RESULTS else None


async def outcome_blocks(
    state: GameState, result: ActionResult, ctx: SessionContext, locale: Locale
) -> tuple[Block, ...]:
    """Convierte el resultado del motor en pantalla; el texto del narrador no toca el estado."""
    if result.rejection is not None:
        rejection = result.rejection
        item = rejection.detail.replace("_", " ")
        return (line(f"reject.{rejection.reason.value}", locale, Role.DANGER, item=item),)
    fixed = fixed_blocks(result, locale)
    if fixed is not None:
        return fixed
    narration = await ctx.narrator.narrate(build_context(state, ctx.story, result.events))
    return (*describe(state, ctx, narration), *combat_blocks(result.events, locale))


def closing_blocks(
    state: GameState, ctx: SessionContext, locale: Locale, quit_now: bool, used: int
) -> tuple[tuple[Block, ...], bool]:
    """Pie de la respuesta y si la llamada terminó (final, colgar o tiempo agotado)."""
    node = ctx.story.nodes[state.node_id]
    if node.is_ending:
        key = "game.victory" if node.outcome == "victory" else "game.defeat"
        return (line(key, locale, Role.TITLE), *hang_up(locale)), True
    if quit_now:
        return hang_up(locale), True
    if used >= ctx.call_limit:
        return (line("call.time_up", locale, Role.DANGER), *hang_up(locale)), True
    return (BLANK, status_line(state, locale, ctx.call_limit - used)), False


def saving_notice(narrator: TurnNarrator, locale: Locale) -> tuple[Block, ...]:
    """Una sola línea en ficción, en el turno en que el tope apaga el LLM (R13.6)."""
    if not narrator.budget.notice_due:
        return ()
    return (line("llm.saving_bandwidth", locale, Role.SYSTEM),)


def attach_llm(
    ctx: SessionContext, payload: TokenPayload
) -> tuple[SessionContext, TurnNarrator | None]:
    """Con LLM configurado, el narrador de este turno lleva el contador de la sesión."""
    if ctx.llm is None:
        return ctx, None
    narrator = ctx.llm.for_turn(payload.llm_calls)
    return replace(ctx, narrator=narrator), narrator


def settle_llm(
    payload: TokenPayload, narrator: TurnNarrator | None, blocks: tuple[Block, ...]
) -> tuple[TokenPayload, tuple[Block, ...]]:
    """Guarda en el token las llamadas gastadas y añade el aviso si el tope apagó el LLM."""
    if narrator is None:
        return payload, blocks
    spent = payload.model_copy(update={"llm_calls": narrator.budget.used})
    return spent, (*blocks, *saving_notice(narrator, payload.locale))


async def take_turn(
    store: StateStore,
    ctx: SessionContext,
    payload: TokenPayload,
    text: str,
    force_drop: bool = False,
) -> CommandResponse:
    handle = payload.handle or ""
    ctx, turn_narrator = attach_llm(ctx, payload)
    state, _ = load_or_start(store, ctx, handle)
    action = await ctx.narrator.interpret(text, build_context(state, ctx.story))
    forced = force_drop or ctx.force_drop
    state, result = apply_action(state, action, ctx.story, ctx.drop_chance, forced)
    if result.ok:
        store.save(handle, SaveGame(state=state))  # También en una caída: la ronda queda intacta.
    if is_drop(result):
        return drop_response(ctx, settle_llm(payload, turn_narrator, ())[0])
    used = payload.turns_used + 1
    quit_now = result.ok and action.action_type == "quit"
    tail, over = closing_blocks(state, ctx, payload.locale, quit_now, used)
    if ctx.story.nodes[state.node_id].is_ending:
        store.delete(handle)  # Un final cierra la partida: la próxima llamada empieza de cero.
    blocks = await outcome_blocks(state, result, ctx, payload.locale)
    updated, blocks = settle_llm(payload, turn_narrator, blocks)
    updated = updated.model_copy(update={"turns_used": used})
    return reply(ctx, updated, (*blocks, *tail), ending=over)

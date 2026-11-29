"""Narrador de un turno: el motor decide, el LLM solo adorna o interpreta (R4.3, R5, P7, P8).

Siempre calcula primero la respuesta offline. El LLM puede (1) añadir una frase de ambiente
a la narración y (2) proponer una acción cuando el parser no entendió la orden. Cualquier fallo
devuelve la respuesta offline. Este módulo nunca recibe ni toca `GameState`.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from telnet_tales.engine.actions import ProposedAction
from telnet_tales.narrator.budget import (
    DEFAULT_DAILY_CAP,
    DEFAULT_SESSION_CAP,
    DailyCounter,
    TurnBudget,
)
from telnet_tales.narrator.chain import ProviderChain, build_chain
from telnet_tales.narrator.guard import guard_action, guard_narration
from telnet_tales.narrator.offline import OfflineNarrator, event_line, node_lines
from telnet_tales.narrator.parser import FALLBACK, clean_words
from telnet_tales.narrator.prompts import interpret_prompt, narration_prompt
from telnet_tales.narrator.provider import NarrationContext

HELP_WORDS = frozenset({"help", "?"})
FLAVOR_POSITION = (
    2  # Tras el título y la descripción del nodo; las salidas siguen siendo del motor.
)


class TurnNarrator:
    """Cumple `NarratorProvider`; se crea en cada turno con el presupuesto de la sesión."""

    def __init__(self, chain: ProviderChain, budget: TurnBudget) -> None:
        super().__init__()
        self._chain = chain
        self.budget = budget
        self._offline = OfflineNarrator()

    async def narrate(self, context: NarrationContext) -> str:
        if not context.recent_events:
            return await self._offline.narrate(context)  # Sin resultado que adornar no se gasta.
        flavor = await self._chain.ask(
            narration_prompt(context), guard_narration, self.budget.try_spend
        )
        notes = [line for line in map(event_line, context.recent_events) if line]
        lines = node_lines(context)
        if flavor is not None:
            lines.insert(FLAVOR_POSITION, flavor)
        return "\n".join([*notes, *lines])

    async def interpret(self, text: str, context: NarrationContext) -> ProposedAction:
        action = await self._offline.interpret(text, context)
        if not self._offline_failed(text, action):
            return action
        proposed = await self._chain.ask(
            interpret_prompt(text, context), guard_action, self.budget.try_spend
        )
        return action if proposed is None else proposed

    @staticmethod
    def _offline_failed(text: str, action: ProposedAction) -> bool:
        """El parser devuelve `help` para lo que no entiende; un `help` escrito no es fallo."""
        words = clean_words(text)
        return action == FALLBACK and bool(words) and words[0] not in HELP_WORDS


@dataclass(frozen=True)
class LlmGate:
    """Lo que comparten todas las sesiones: cadena, contador diario y topes."""

    chain: ProviderChain
    store: DailyCounter
    now: Callable[[], float]
    session_cap: int = DEFAULT_SESSION_CAP
    daily_cap: int = DEFAULT_DAILY_CAP

    def for_turn(self, calls_used: int) -> TurnNarrator:
        budget = TurnBudget(self.store, self.now, self.session_cap, self.daily_cap, calls_used)
        return TurnNarrator(self.chain, budget)


def positive_int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name, "")
    return int(raw) if raw.isdigit() else default


def gate_from_env(
    env: Mapping[str, str], store: DailyCounter, now: Callable[[], float]
) -> LlmGate | None:
    """`None` (todo offline) salvo que `LLM_PROVIDER` pida un proveedor disponible."""
    chain = build_chain(env, now)
    if chain is None:
        return None
    return LlmGate(
        chain,
        store,
        now,
        positive_int(env, "SESSION_LLM_CALL_CAP", DEFAULT_SESSION_CAP),
        positive_int(env, "DAILY_LLM_CALL_CAP", DEFAULT_DAILY_CAP),
    )

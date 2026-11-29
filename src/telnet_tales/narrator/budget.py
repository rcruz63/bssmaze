"""Topes de gasto del LLM: por sesión (en el token) y por día (contador atómico) (R13.5, P15).

Al llegar a un tope, o si el contador falla, el resto de la sesión usa el narrador offline.
Se cuenta cada intento a un proveedor, así el gasto máximo es exacto aunque haya reintentos.
"""

import logging
import time
from collections.abc import Callable
from typing import Protocol

LOG = logging.getLogger(__name__)
DEFAULT_SESSION_CAP = 30
DEFAULT_DAILY_CAP = 300


class DailyCounter(Protocol):
    """Subconjunto de `DailyBudget` del servidor; se declara aquí para no importar `server`."""

    def try_consume(self, day: str, cap: int) -> bool: ...


def utc_day(now: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now))


class TurnBudget:
    """Presupuesto de un turno. `used` viaja en el token: pasar de `session_cap` marca 'apagado'."""

    def __init__(
        self,
        store: DailyCounter,
        now: Callable[[], float],
        session_cap: int,
        daily_cap: int,
        used: int,
    ) -> None:
        super().__init__()
        self._store = store
        self._now = now
        self._session_cap = session_cap
        self._daily_cap = daily_cap
        self.used = used
        self.notice_due = False  # Verdadero solo en el turno que apaga el LLM: aviso una vez.

    def _switch_off(self) -> bool:
        self.used = self._session_cap + 1
        self.notice_due = True
        return False

    def _daily_allows(self) -> bool:
        try:
            return self._store.try_consume(utc_day(self._now()), self._daily_cap)
        except Exception as error:  # noqa: BLE001 - un almacén roto nunca debe gastar ni romper
            LOG.warning("llm daily budget unavailable: %s", type(error).__name__)
            return False

    def try_spend(self) -> bool:
        if self.used > self._session_cap:
            return False
        if self.used == self._session_cap or not self._daily_allows():
            return self._switch_off()
        self.used += 1
        return True

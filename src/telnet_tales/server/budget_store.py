"""Tope diario de llamadas al LLM: Protocol y versión en memoria (R13.5)."""

from threading import Lock
from typing import Protocol


class DailyBudget(Protocol):
    def try_consume(self, day: str, cap: int) -> bool:
        """Consume una llamada del día `YYYY-MM-DD`; devuelve False si ya se alcanzó el tope."""
        ...


class MemoryBudget:
    def __init__(self) -> None:
        super().__init__()
        self._calls: dict[str, int] = {}
        self._lock = Lock()

    def try_consume(self, day: str, cap: int) -> bool:
        # El cerrojo hace atómica la comprobación y el incremento, como `ConditionExpression`.
        with self._lock:
            used = self._calls.get(day, 0)
            if used >= cap:
                return False
            self._calls[day] = used + 1
            return True

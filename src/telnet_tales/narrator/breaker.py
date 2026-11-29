"""Cortacircuitos simple por proveedor, con reloj inyectable (R4.3, R4.10)."""

from collections.abc import Callable

FAILURE_LIMIT = 3  # Fallos seguidos que apagan un proveedor.
COOLDOWN_SECONDS = 60.0


class CircuitBreaker:
    def __init__(
        self,
        clock: Callable[[], float],
        failure_limit: int = FAILURE_LIMIT,
        cooldown: float = COOLDOWN_SECONDS,
    ) -> None:
        super().__init__()
        self._clock = clock
        self._limit = failure_limit
        self._cooldown = cooldown
        self._failures: dict[str, int] = {}
        self._open_until: dict[str, float] = {}

    def allow(self, name: str) -> bool:
        return self._clock() >= self._open_until.get(name, 0.0)

    def record_success(self, name: str) -> None:
        self._failures[name] = 0

    def record_failure(self, name: str) -> None:
        count = self._failures.get(name, 0) + 1
        self._failures[name] = count
        if count >= self._limit:
            # Tras el enfriamiento se da una oportunidad: otro fallo reabre el circuito.
            self._open_until[name] = self._clock() + self._cooldown
            self._failures[name] = self._limit - 1

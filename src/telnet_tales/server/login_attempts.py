"""Bloqueo progresivo de login por IP: Protocol y versión en memoria (R13.3)."""

from threading import Lock
from typing import Protocol

MAX_LOCKOUT_SECONDS = 900  # Un bloqueo de 15 minutos frena la fuerza bruta sin encerrar a nadie.


def lockout_seconds(failures: int) -> int:
    """Crece como 2**n y se corta en el tope: nunca baja al sumar un fallo (P16)."""
    return min(1 << min(failures, 10), MAX_LOCKOUT_SECONDS)


class LoginAttempts(Protocol):
    def register_failure(self, ip: str, now: float) -> None: ...

    def blocked_until(self, ip: str, now: float) -> float | None:
        """Instante en que acaba el bloqueo, o None si la IP puede intentarlo."""
        ...

    def reset(self, ip: str) -> None: ...


class MemoryAttempts:
    def __init__(self) -> None:
        super().__init__()
        self._failures: dict[str, int] = {}
        self._until: dict[str, float] = {}
        self._lock = Lock()

    def register_failure(self, ip: str, now: float) -> None:
        with self._lock:
            count = self._failures.get(ip, 0) + 1
            self._failures[ip] = count
            # `max` evita que un reloj que retrocede acorte un bloqueo ya impuesto.
            self._until[ip] = max(self._until.get(ip, 0.0), now + lockout_seconds(count))

    def blocked_until(self, ip: str, now: float) -> float | None:
        until = self._until.get(ip)
        return until if until is not None and until > now else None

    def reset(self, ip: str) -> None:
        with self._lock:
            self._failures.pop(ip, None)
            self._until.pop(ip, None)

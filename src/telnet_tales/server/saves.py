"""Guardado de partidas: modelo `SaveGame` y Protocol `SaveStore` (R10.1, R10.4)."""

import re
from typing import Protocol

from telnet_tales.engine.models import FrozenModel, GameState

HANDLE_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,16}")


class InvalidHandleError(ValueError):
    """Un alias fuera del patrón nunca debe llegar a una clave ni a un nombre de archivo."""


def is_valid_handle(handle: str) -> bool:
    return HANDLE_PATTERN.fullmatch(handle) is not None


def require_valid_handle(handle: str) -> str:
    # Evita rutas como `../x` en `FileStore` y claves ajenas en DynamoDB (R10.3).
    if not is_valid_handle(handle):
        raise InvalidHandleError("handle must match [A-Za-z0-9_-]{1,16}")
    return handle


class SaveGame(FrozenModel):
    # Solo el estado validado: sin secretos ni tokens (R10.3). `version` permite migrar.
    version: int = 1
    state: GameState


class SaveStore(Protocol):
    def load(self, player_id: str) -> SaveGame | None: ...

    def save(self, player_id: str, save_game: SaveGame) -> None: ...

    def delete(self, player_id: str) -> None: ...

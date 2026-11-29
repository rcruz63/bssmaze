"""`MemoryStore`: todo el estado en memoria, para pruebas y desarrollo (ADR 0009)."""

from telnet_tales.server.budget_store import MemoryBudget
from telnet_tales.server.login_attempts import MemoryAttempts
from telnet_tales.server.saves import SaveGame, require_valid_handle


class MemorySaves:
    def __init__(self) -> None:
        super().__init__()
        self._saves: dict[str, str] = {}

    def load(self, player_id: str) -> SaveGame | None:
        raw = self._saves.get(require_valid_handle(player_id))
        # Se guarda JSON y no el objeto: así memoria y archivo validan igual al leer.
        return None if raw is None else SaveGame.model_validate_json(raw)

    def save(self, player_id: str, save_game: SaveGame) -> None:
        self._saves[require_valid_handle(player_id)] = save_game.model_dump_json()

    def delete(self, player_id: str) -> None:
        self._saves.pop(require_valid_handle(player_id), None)


class MemoryStore(MemorySaves, MemoryBudget, MemoryAttempts):
    """Cumple `StateStore`; los tres `__init__` se encadenan con `super()`."""

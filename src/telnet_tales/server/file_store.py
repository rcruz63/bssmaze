"""`FileStore`: un JSON por alias para el juego local (R10.1, R10.2)."""

import os
import uuid
from pathlib import Path

from pydantic import ValidationError

from telnet_tales.server.budget_store import MemoryBudget
from telnet_tales.server.login_attempts import MemoryAttempts
from telnet_tales.server.saves import SaveGame, require_valid_handle


class FileSaves:
    def __init__(self, directory: Path) -> None:
        super().__init__()
        self._directory = directory
        directory.mkdir(parents=True, exist_ok=True)

    def _path(self, player_id: str) -> Path:
        return self._directory / f"{require_valid_handle(player_id)}.json"

    def load(self, player_id: str) -> SaveGame | None:
        path = self._path(player_id)
        if not path.exists():
            return None
        try:
            return SaveGame.model_validate_json(path.read_text(encoding="utf-8"))
        except (ValidationError, UnicodeDecodeError):
            # Un guardado roto se aparta para investigarlo y la partida empieza de nuevo (R10.2).
            path.replace(path.with_suffix(".bad"))
            return None

    def save(self, player_id: str, save_game: SaveGame) -> None:
        path = self._path(player_id)
        # Nombre único por escritura: dos guardados a la vez del mismo alias no se pisan el `.tmp`.
        temporary = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
        temporary.write_text(save_game.model_dump_json(), encoding="utf-8")
        # `replace` es atómico: una caída a mitad de escritura no deja un JSON a medias.
        os.replace(temporary, path)

    def delete(self, player_id: str) -> None:
        self._path(player_id).unlink(missing_ok=True)


class FileStore(FileSaves, MemoryBudget, MemoryAttempts):
    """Cumple `StateStore`; tope y bloqueos viven en memoria (juego local, un solo proceso)."""

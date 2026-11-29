"""Arranque de la Lambda: lee el entorno una vez y arma almacén y contexto (R7.2, R13)."""

import tempfile
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from telnet_tales.narrator.turn import gate_from_env
from telnet_tales.server.auth import AuthConfig
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.dynamo_state import DynamoStateStore
from telnet_tales.server.file_store import FileStore
from telnet_tales.server.state import StateStore


@dataclass(frozen=True)
class Runtime:
    """Lo que sobrevive entre invocaciones calientes: nada del jugador, solo configuración."""

    store: StateStore
    context: SessionContext


def build_store(env: Mapping[str, str]) -> StateStore:
    table = env.get("STATE_TABLE_NAME", "").strip()
    if table:
        return DynamoStateStore(table)
    # Sin tabla (desarrollo o prueba del zip) los guardados van a un directorio temporal.
    return FileStore(Path(env.get("SAVES_DIR") or Path(tempfile.gettempdir()) / "telnet_tales"))


def build_runtime(env: Mapping[str, str], store: StateStore | None = None) -> Runtime:
    """Falla con `AuthConfigError` si faltan credenciales: el servicio no abre sin login."""
    chosen = store if store is not None else build_store(env)
    base = SessionContext(story=load_default_story(), auth=AuthConfig.from_env(env))
    # `offline` es el valor por defecto: sin `LLM_PROVIDER=bedrock` no se gasta nada (R4.5).
    gate = gate_from_env(env, chosen, base.now)
    return Runtime(chosen, replace(base, llm=gate))

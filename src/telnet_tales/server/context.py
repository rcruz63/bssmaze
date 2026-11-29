"""Dependencias de una petición: historia, narrador, reloj y semilla, todo inyectable."""

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from telnet_tales.engine.combat_tuning import DROP_CHANCE
from telnet_tales.engine.story_models import Story
from telnet_tales.narrator.offline import OfflineNarrator
from telnet_tales.narrator.provider import NarratorProvider
from telnet_tales.narrator.turn import LlmGate
from telnet_tales.server.auth import AuthConfig
from telnet_tales.stories.loader import load_story

DEFAULT_STORY_PATH = Path(__file__).resolve().parents[3] / "stories" / "haunted_maze.yaml"
DEFAULT_CALL_LIMIT = 40  # Turnos por llamada (R8.2): se cuentan en turnos, no en segundos.


def random_seed() -> int:
    return secrets.randbits(32)


@dataclass(frozen=True)
class SessionContext:
    """Lo que el transporte aporta en cada petición; la fachada no lee el entorno ni el reloj."""

    story: Story
    auth: AuthConfig
    client_id: str = "local"
    narrator: NarratorProvider = field(default_factory=OfflineNarrator)
    # `None` = todo offline (valor por defecto: nada gasta dinero salvo que el arranque lo pida).
    llm: LlmGate | None = None
    now: Callable[[], float] = time.time
    new_seed: Callable[[], int] = random_seed
    call_limit: int = DEFAULT_CALL_LIMIT
    # `None` apaga la caída. `force_drop` y `dev_mode` solo los pone el arranque local o una prueba;
    # ningún comando público del jugador los activa (sería hacer trampa con la función estrella).
    drop_chance: float | None = DROP_CHANCE
    force_drop: bool = False
    dev_mode: bool = False


def load_default_story() -> Story:
    return load_story(DEFAULT_STORY_PATH)

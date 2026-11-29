"""Caída de portadora: decisión pura con la RNG del motor al inicio de cada ronda (R9.1, R9.4).

La decisión no toca E/S: devuelve si cae la línea y el estado con una tirada más. El servidor
guarda ese estado tal cual, así al reconectar los dados siguen donde estaban (P12).
"""

import random

from telnet_tales.engine.models import GameState


def drop_roll(seed: int, draw_count: int) -> float:
    """Valor en [0, 1) fijado por la semilla y la posición en la secuencia de tiradas.

    Es una función de (semilla, tiradas hechas): no consume la secuencia de d20 ni hace falta
    repetirla, y la misma partida decide siempre lo mismo (R1.3).
    """
    return random.Random(f"carrier:{seed}:{draw_count}").random()


def decide_drop(
    state: GameState, drop_chance: float, force_drop: bool = False
) -> tuple[bool, GameState]:
    """Decide si cae la línea y avanza el contador de tiradas exactamente una vez.

    `force_drop` es solo para pruebas y para el modo de desarrollo: también cuenta una tirada,
    así la repetición de una partida forzada sigue siendo coherente.
    """
    if not 0.0 <= drop_chance <= 1.0:
        raise ValueError("drop_chance must be between 0 and 1")
    dropped = force_drop or drop_roll(state.seed, state.draw_count) < drop_chance
    return dropped, state.model_copy(update={"draw_count": state.draw_count + 1})

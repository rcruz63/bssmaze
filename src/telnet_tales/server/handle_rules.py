"""Reglas del alias en el aviso de entrada: qué es válido y qué es una orden (R8.1)."""

from typing import Literal

from telnet_tales.server.saves import is_valid_handle

# Palabras que el jugador escribe esperando una orden; como alias confunden (playtest).
RESERVED_HANDLES = frozenset({"help", "?", "quit", "q", "look", "restart", "go"})
HELP_WORDS = frozenset({"help", "?"})

HandleProblem = Literal["help", "reserved", "format"]


def handle_problem(text: str) -> HandleProblem | None:
    """None si el texto sirve de alias; si no, el motivo para elegir el mensaje."""
    word = text.strip().lower()
    if word in HELP_WORDS:
        return "help"
    if word in RESERVED_HANDLES or word.startswith("/") or word.isdigit():
        return "reserved"
    # El guardado acepta también alias con número delante (saves viejos); el aviso es más estricto.
    return None if word[:1].isalpha() and is_valid_handle(text.strip()) else "format"

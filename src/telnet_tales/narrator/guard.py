"""Guardia de la salida del LLM: JSON estricto, lista blanca y texto limpio (R4.3, R5.5, P7, P8).

Es una función pura sobre texto: no recibe ni devuelve `GameState`, así el modelo no tiene
ningún camino hacia el estado. Todo lo dudoso devuelve `None` y el turno cae al narrador offline.
"""

import json
import re

from pydantic import ValidationError

from telnet_tales.engine.actions import ProposedAction, parse_proposed_action
from telnet_tales.engine.models import FrozenModel

MAX_RAW_CHARS = 2000  # Una respuesta más larga no es una frase de narración: se descarta.
MAX_NARRATION_CHARS = 280
IAC = "\xff"  # Byte Telnet "Interpret As Command": jamás debe llegar al cliente.
# Secuencia CSI completa o ESC + un carácter. Quitar solo el ESC dejaría `[31m` visible.
ESCAPE_PATTERN = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b.?", re.DOTALL)


class LlmNarration(FrozenModel):
    narration: str


def clean_text(text: str) -> str:
    """Quita escapes ANSI, controles y el byte IAC; deja una sola línea de texto imprimible."""
    without_escape = ESCAPE_PATTERN.sub("", text)
    printable = "".join(ch if ch.isprintable() and ch != IAC else " " for ch in without_escape)
    return " ".join(printable.split())


def parse_object(raw: str) -> dict[str, object] | None:
    """Extrae el primer objeto JSON, aunque el modelo lo envuelva en ``` o en texto."""
    if len(raw) > MAX_RAW_CHARS:
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(raw[start : end + 1])
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def guard_narration(raw: str) -> str | None:
    data = parse_object(raw)
    if data is None:
        return None
    try:
        narration = LlmNarration.model_validate(data).narration
    except ValidationError:
        return None
    text = clean_text(narration)[:MAX_NARRATION_CHARS].rstrip()
    return text or None


def guard_action(raw: str) -> ProposedAction | None:
    """Solo acepta `action_type` y `target`; el motor sigue validando contra las reglas."""
    data = parse_object(raw)
    if data is None:
        return None
    target = data.get("target")
    if isinstance(target, str):
        data = {**data, "target": clean_text(target) or None}
    parsed = parse_proposed_action(data)
    return parsed if isinstance(parsed, ProposedAction) else None

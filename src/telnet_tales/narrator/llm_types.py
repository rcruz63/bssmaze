"""Tipos comunes de los proveedores LLM: prompt, modelo de texto y error (R4.6)."""

from typing import Protocol

from telnet_tales.engine.models import FrozenModel

MAX_OUTPUT_TOKENS = 350  # Tope de salida: la narración es de una o dos frases.


class Prompt(FrozenModel):
    system: str
    user: str
    max_tokens: int = MAX_OUTPUT_TOKENS


class ProviderError(Exception):
    """Fallo de un proveedor (red, tiempo, credenciales). Nunca lleva el texto del prompt."""


class TextModel(Protocol):
    """Adaptador fino de un LLM: texto dentro, texto fuera. La validación es del guard."""

    name: str

    async def complete(self, prompt: Prompt) -> str: ...

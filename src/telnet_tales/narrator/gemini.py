"""Adaptador fino de Gemini con `google-genai` (R4.6, R4.8, ADR 0006).

Llamada comprobada contra la documentación del SDK (2026-11-29):
`client.aio.models.generate_content(model=..., contents=..., config=GenerateContentConfig(...))`.
Modelo y clave llegan por parámetro (env `GEMINI_MODEL` y `GEMINI_API_KEY`); sin clave no se crea.
"""

import asyncio
import logging
from typing import Any, Protocol

from telnet_tales.narrator.llm_types import Prompt, ProviderError

LOG = logging.getLogger(__name__)
TIMEOUT_SECONDS = 8.0
TEMPERATURE = 0.7


class GeminiClient(Protocol):
    """Parte de `client.aio.models` que usamos; los tests aportan una falsa."""

    async def generate_content(self, *, model: str, contents: str, config: Any) -> Any: ...  # noqa: ANN401


def make_client(api_key: str) -> GeminiClient:
    from google import genai  # noqa: PLC0415 - perezoso: solo si hay clave

    client: GeminiClient = genai.Client(api_key=api_key).aio.models
    return client


def make_config(prompt: Prompt) -> Any:  # noqa: ANN401 - tipo del SDK, importado tarde
    from google.genai import types  # noqa: PLC0415

    return types.GenerateContentConfig(
        system_instruction=prompt.system,
        max_output_tokens=prompt.max_tokens,
        temperature=TEMPERATURE,
        http_options=types.HttpOptions(timeout=int(TIMEOUT_SECONDS * 1000)),
    )


class GeminiModel:
    name = "gemini"

    def __init__(self, model: str, api_key: str, client: GeminiClient | None = None) -> None:
        super().__init__()
        self._model = model
        self._api_key = api_key
        self._client = client

    async def complete(self, prompt: Prompt) -> str:
        try:
            self._client = self._client or make_client(self._api_key)
            async with asyncio.timeout(TIMEOUT_SECONDS):
                response = await self._client.generate_content(
                    model=self._model, contents=prompt.user, config=make_config(prompt)
                )
            text = getattr(response, "text", None)
        except Exception as error:
            # Nunca se registra el mensaje: algunos errores del SDK incluyen la URL con la clave.
            LOG.warning("gemini call failed: %s", type(error).__name__)
            raise ProviderError(f"gemini: {type(error).__name__}") from error
        if not isinstance(text, str):
            raise ProviderError("gemini: empty response")
        return text

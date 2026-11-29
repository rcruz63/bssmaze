"""Adaptador fino de Amazon Bedrock con la API Converse (R4.6, R4.8, ADR 0006).

`boto3` se importa tarde: ya viene en el runtime de Lambda y los tests usan un cliente falso.
El id del modelo llega siempre por parámetro (env `BEDROCK_MODEL_ID`), nunca está en el código.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from telnet_tales.narrator.llm_types import Prompt, ProviderError

LOG = logging.getLogger(__name__)
TIMEOUT_SECONDS = 8.0
THROTTLE_CODES = frozenset({"ThrottlingException", "TooManyRequestsException"})
RETRY_DELAY_SECONDS = 0.3  # Un único reintento rápido: más aumentaría el gasto y la espera.
TEMPERATURE = 0.7


class ConverseClient(Protocol):
    """Parte del cliente `bedrock-runtime` que usamos; los tests aportan una falsa."""

    def converse(self, **kwargs: Any) -> dict[str, Any]: ...  # noqa: ANN401


def make_client(region: str) -> ConverseClient:
    import boto3  # noqa: PLC0415 - perezoso a propósito: no hace falta en el zip ni en tests
    from botocore.config import Config  # noqa: PLC0415

    # Sin reintentos propios del SDK: el único reintento es el de estrangulamiento de abajo.
    config = Config(connect_timeout=3, read_timeout=TIMEOUT_SECONDS, retries={"max_attempts": 1})
    client: ConverseClient = boto3.client("bedrock-runtime", region_name=region, config=config)
    return client


def error_code(error: Exception) -> str:
    response = getattr(error, "response", None)
    code = response.get("Error", {}).get("Code", "") if isinstance(response, dict) else ""
    return str(code)


def reply_text(response: dict[str, Any]) -> str:
    try:
        parts = response["output"]["message"]["content"]
        return "".join(str(part["text"]) for part in parts if "text" in part)
    except (KeyError, TypeError) as error:
        raise ProviderError("bedrock: unexpected response shape") from error


class BedrockModel:
    name = "bedrock"

    def __init__(
        self,
        model_id: str,
        region: str,
        client: ConverseClient | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        super().__init__()
        self._model_id = model_id
        self._region = region
        self._client = client
        self._sleep = sleep
        self.last_usage: tuple[int, int] = (0, 0)  # (tokens de entrada, de salida), para el smoke.

    def _request(self, prompt: Prompt) -> dict[str, Any]:
        client = self._client or make_client(self._region)
        self._client = client
        return client.converse(
            modelId=self._model_id,
            system=[{"text": prompt.system}],
            messages=[{"role": "user", "content": [{"text": prompt.user}]}],
            inferenceConfig={"maxTokens": prompt.max_tokens, "temperature": TEMPERATURE},
        )

    async def _attempt(self, prompt: Prompt) -> dict[str, Any]:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            return await asyncio.to_thread(self._request, prompt)

    async def _call(self, prompt: Prompt) -> dict[str, Any]:
        try:
            return await self._attempt(prompt)
        except Exception as error:
            if error_code(error) not in THROTTLE_CODES:
                raise
        await self._sleep(RETRY_DELAY_SECONDS)
        return await self._attempt(prompt)

    async def complete(self, prompt: Prompt) -> str:
        try:
            response = await self._call(prompt)
        except ProviderError:
            raise
        except Exception as error:
            # Solo el tipo de error: el mensaje puede traer ids de cuenta, nunca texto del prompt.
            LOG.warning("bedrock call failed: %s %s", type(error).__name__, error_code(error))
            raise ProviderError(f"bedrock: {type(error).__name__}") from error
        usage = response.get("usage", {})
        self.last_usage = (int(usage.get("inputTokens", 0)), int(usage.get("outputTokens", 0)))
        return reply_text(response)

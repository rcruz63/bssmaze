"""Cadena de proveedores: Bedrock -> Gemini -> offline (R4.6, R4.10, ADR 0006).

`LLM_PROVIDER` elige el primer eslabón y la disponibilidad decide el resto. Sin variable, o con
`LLM_DISABLED=1`, no hay cadena y todo es offline: nada gasta dinero por accidente.
"""

import logging
from collections.abc import Callable, Mapping, Sequence

from telnet_tales.narrator.bedrock import BedrockModel
from telnet_tales.narrator.breaker import CircuitBreaker
from telnet_tales.narrator.gemini import GeminiModel
from telnet_tales.narrator.llm_types import Prompt, TextModel

LOG = logging.getLogger(__name__)
DEFAULT_REGION = "us-east-1"
ON_VALUES = frozenset({"1", "true", "yes", "on"})


class ProviderChain:
    """Prueba cada proveedor disponible; devuelve `None` si ninguno da salida válida."""

    def __init__(self, models: Sequence[TextModel], breaker: CircuitBreaker) -> None:
        super().__init__()
        self.models = tuple(models)
        self._breaker = breaker

    async def ask[T](
        self, prompt: Prompt, parse: Callable[[str], T | None], spend: Callable[[], bool]
    ) -> T | None:
        for model in self.models:
            if not self._breaker.allow(model.name):
                continue
            if not spend():
                return None  # Tope alcanzado: ningún otro proveedor puede gastar más.
            result = await self._try(model, prompt, parse)
            if result is not None:
                return result
        return None

    async def _try[T](
        self, model: TextModel, prompt: Prompt, parse: Callable[[str], T | None]
    ) -> T | None:
        try:
            parsed = parse(await model.complete(prompt))
        except Exception as error:  # noqa: BLE001 - cualquier fallo de un proveedor es un respaldo
            LOG.warning("llm provider %s failed: %s", model.name, type(error).__name__)
            parsed = None
        if parsed is None:
            self._breaker.record_failure(model.name)
        else:
            self._breaker.record_success(model.name)
        return parsed


def build_models(env: Mapping[str, str]) -> list[TextModel]:
    """Modelos disponibles en el orden de la cadena según `LLM_PROVIDER`."""
    mode = env.get("LLM_PROVIDER", "").strip().lower()
    if (
        mode not in ("auto", "bedrock", "gemini")
        or env.get("LLM_DISABLED", "").lower() in ON_VALUES
    ):
        return []
    models: list[TextModel] = []
    if mode in ("auto", "bedrock"):
        models += _bedrock(env)
    if mode in ("auto", "bedrock", "gemini"):
        models += _gemini(env)
    return models


def _bedrock(env: Mapping[str, str]) -> list[TextModel]:
    model_id = env.get("BEDROCK_MODEL_ID", "").strip()
    if not model_id:
        LOG.info("llm: bedrock skipped (no BEDROCK_MODEL_ID)")
        return []
    return [BedrockModel(model_id, env.get("AWS_REGION") or DEFAULT_REGION)]


def _gemini(env: Mapping[str, str]) -> list[TextModel]:
    key, model = env.get("GEMINI_API_KEY", ""), env.get("GEMINI_MODEL", "").strip()
    if not key or not model:
        LOG.info("llm: gemini skipped (no GEMINI_API_KEY or GEMINI_MODEL)")
        return []
    return [GeminiModel(model, key)]


def build_chain(env: Mapping[str, str], clock: Callable[[], float]) -> ProviderChain | None:
    models = build_models(env)
    return ProviderChain(models, CircuitBreaker(clock)) if models else None

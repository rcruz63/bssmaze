"""Dobles de prueba de los proveedores: ningún cliente toca la red."""

from collections.abc import Callable

from telnet_tales.narrator.llm_types import Prompt, ProviderError


class ScriptedModel:
    """Responde con una lista de salidas; una excepción de la lista se lanza como error."""

    def __init__(self, name: str, outputs: list[str | Exception]) -> None:
        self.name = name
        self.outputs = outputs
        self.prompts: list[Prompt] = []

    async def complete(self, prompt: Prompt) -> str:
        self.prompts.append(prompt)
        output = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        if isinstance(output, Exception):
            raise output
        return output


class FailingModel(ScriptedModel):
    def __init__(self, name: str) -> None:
        super().__init__(name, [ProviderError("down")])


class FakeClock:
    def __init__(self, start: float = 1_000.0) -> None:
        self.value = start

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


NARRATION_OK = '{"narration": "The hall hums. Somewhere a modem sighs."}'
ACTION_TAKE = '{"action_type": "take", "target": "lamp"}'
Handler = Callable[[Prompt], str]

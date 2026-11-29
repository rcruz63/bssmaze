"""El smoke de pago se niega a pasar de 10 llamadas; `list_models` no falla sin red."""

import asyncio

import pytest

import llm_smoke
from telnet_tales.narrator import list_models
from telnet_tales.narrator.llm_types import Prompt


class FakeBedrock:
    last_usage = (5, 2)

    def __init__(self) -> None:
        self.calls = 0

    async def complete(self, prompt: Prompt) -> str:
        self.calls += 1
        assert prompt.max_tokens == 200
        return "{}"


def test_meter_refuses_more_than_ten_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BEDROCK_MODEL_ID", "fake")
    model = FakeBedrock()
    meter = llm_smoke.Meter(model)  # type: ignore[arg-type]
    prompt = Prompt(system="s", user="u")
    for _ in range(llm_smoke.MAX_CALLS):
        asyncio.run(meter.run("x", prompt))
    with pytest.raises(SystemExit):
        asyncio.run(meter.run("x", prompt))
    assert model.calls == 10 and meter.tokens == (50, 20)


def test_smoke_skips_without_configuration(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    assert llm_smoke.main() == 2
    assert "SKIPPED" in capsys.readouterr().out


def test_list_models_reports_missing_pieces_without_raising(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(region: str) -> list[str]:
        raise RuntimeError(region)

    monkeypatch.setattr(list_models, "bedrock_lines", broken)
    lines = list(list_models.collect({}))
    assert lines == ["bedrock: unavailable (RuntimeError)", "gemini: skipped (no GEMINI_API_KEY)"]


def test_list_models_prints_gemini_ids_with_a_fake_client(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(list_models, "bedrock_lines", lambda region: ["bedrock model x"])
    monkeypatch.setattr(list_models, "gemini_lines", lambda key: [f"gemini model {len(key)}"])
    assert list(list_models.collect({"GEMINI_API_KEY": "abc"})) == [
        "bedrock model x",
        "gemini model 3",
    ]

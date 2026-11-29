"""Transcripción dorada: un guion fijo debe producir exactamente los mismos bytes.

Para regenerar tras un cambio de pantalla intencionado: `uv run python -m tests.server.golden_make`.
"""

from pathlib import Path

from tests.server.session_driver import Driver

GOLDEN = Path(__file__).parent / "golden" / "first_call.ans"
SCRIPT = ["ana", "1", "look", "go north", "take lantern", "inventory", "help", "go west", "quit"]


def transcript() -> bytes:
    driver = Driver()
    responses = [driver.login(), *driver.run(SCRIPT)]
    return "".join(f"{r.output}\x00\r\n" for r in responses).encode("utf-8")


def test_first_call_matches_the_golden_file() -> None:
    assert transcript() == GOLDEN.read_bytes()

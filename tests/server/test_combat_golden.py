"""Transcripción dorada del primer combate: semilla 7 y guion fijo, bytes idénticos.

Para regenerar tras un cambio de combate intencionado: `uv run python -m tests.server.golden_make`.
"""

from pathlib import Path

from tests.server.session_driver import Driver

GOLDEN = Path(__file__).parent / "golden" / "first_fight.ans"
SCRIPT = [
    *("ana", "1", "go north", "take lantern", "go down", "go east"),
    *("go north", "attack", "attack", "attack", "take iron key", "inventory"),
]


def transcript() -> bytes:
    driver = Driver()
    responses = [driver.login(), *driver.run(SCRIPT)]
    return "".join(f"{r.output}\x00\r\n" for r in responses).encode("utf-8")


def test_first_fight_matches_the_golden_file() -> None:
    assert transcript() == GOLDEN.read_bytes()

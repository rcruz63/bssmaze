"""Transcripción dorada de una caída de portadora y su reanudación (semilla 7).

Para regenerar tras un cambio intencionado: `uv run python -m tests.server.golden_make`.
"""

import dataclasses
from pathlib import Path

from tests.server.session_driver import Driver

GOLDEN = Path(__file__).parent / "golden" / "carrier_drop.ans"
WALK = ["ana", "1", "go north", "take lantern", "go down", "go east", "go north"]


def transcript() -> bytes:
    first = Driver()
    first.login()
    first.run(WALK)
    first.ctx = dataclasses.replace(first.ctx, force_drop=True)
    dropped = first.say("attack")
    second = Driver(store=first.store)
    responses = [dropped, second.login(), *second.run(["ana", "1", "attack", "attack"])]
    return "".join(f"{r.output}\x00\r\n" for r in responses).encode("utf-8")


def test_drop_and_resume_match_the_golden_file() -> None:
    assert transcript() == GOLDEN.read_bytes()

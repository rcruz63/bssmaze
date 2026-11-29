"""Humo del corredor local: una llamada completa por stdin, sin red."""

import io
import re
from pathlib import Path

import pytest

import play_local

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_runner_plays_a_short_call(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    script = "guest\nguest\nana\n1\ngo north\nquit\n"
    monkeypatch.setattr("sys.stdin", io.StringIO(script))
    monkeypatch.setattr("sys.argv", ["play_local", "--saves", str(tmp_path), "--seed", "3"])
    for name in ("WEB_USER", "WEB_PASSWORD", "AUTH_SECRET"):
        monkeypatch.delenv(name, raising=False)
    play_local.main()
    output = ANSI.sub("", capsys.readouterr().out)
    assert "The Dark Hall" in output and "NO CARRIER" in output
    assert (tmp_path / "ana.json").exists()

"""Terminal web: el texto del servidor no se transforma y el JS se prueba con `node` (14.4, 14.8).

Aquí se ejecuta `node --test` si existe en la máquina; si no, la comprobación textual de abajo
sigue protegiendo la regla. La prueba textual es la que corre siempre.
"""

import hashlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "static"
# `editor.js` solo toca lo que escribe el jugador; el resto toca o pasa texto del servidor.
SERVER_TEXT_FILES = ["terminal.js", "api.js", "pacing.js", "palettes.js"]
FORBIDDEN_JS = re.compile(
    r"\.(replace|replaceAll|toUpperCase|toLowerCase|normalize|trim\w*|slice|substr\w*|split"
    r"|padStart|padEnd|repeat|concat|match\w*|localeCompare)\(|\bJSON\.stringify\(\s*data"
)
FORBIDDEN_CSS = re.compile(r"text-transform|font-variant|(?<![-\w])content\s*:|::?(before|after)")


def code_of(name: str) -> str:
    text = (STATIC / name).read_text(encoding="utf-8")
    return re.sub(r"//.*", "", text)  # Los comentarios no son código.


@pytest.mark.parametrize("name", SERVER_TEXT_FILES)
def test_no_text_transform_in_scripts_that_see_server_output(name: str) -> None:
    assert FORBIDDEN_JS.search(code_of(name)) is None


def test_server_output_goes_only_to_the_pacer_and_the_terminal() -> None:
    uses = re.findall(r".*\bdata\.output\b.*", code_of("terminal.js"))
    assert len(uses) == 2  # La comprobación de tipo y `paced(data.output)`; nada más.
    assert any("paced(data.output)" in use for use in uses)


def test_css_never_rewrites_text() -> None:
    css = re.sub(r"/\*.*?\*/", "", (STATIC / "crt.css").read_text(encoding="utf-8"), flags=re.S)
    assert FORBIDDEN_CSS.search(css) is None


def test_session_token_is_never_persisted() -> None:
    scripts = " ".join(code_of(name) for name in SERVER_TEXT_FILES)
    assert not re.search(r"localStorage|sessionStorage|document\.cookie|indexedDB", scripts)


def test_no_cdn_and_no_cross_origin_requests() -> None:
    for name in ("index.html", "terminal.js", "api.js"):
        assert not re.search(r"https?://(?!www\.w3\.org)", code_of(name)), name


def test_static_files_stay_under_the_line_limit() -> None:
    own = [path for path in STATIC.iterdir() if path.is_file()]
    assert own and all(len(p.read_text("utf-8").splitlines()) <= 200 for p in own)


def test_vendor_files_match_the_recorded_hashes() -> None:
    notes = (STATIC / "vendor" / "README.md").read_text(encoding="utf-8")
    for name in ("xterm.js", "xterm.css", "LICENSE-xterm"):
        digest = hashlib.sha256((STATIC / "vendor" / name).read_bytes()).hexdigest()
        assert digest in notes, name


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_javascript_unit_tests_pass_under_node() -> None:
    done = subprocess.run(
        ["node", "--test", *map(str, (ROOT / "tests" / "web").glob("*.test.mjs"))],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout[-2000:]


def test_baud_hint_is_visible_on_the_page_and_in_the_banner() -> None:
    # Sin pista, un juez a 2400 baudios espera ~10 s antes del menú (playtest_baud.py).
    assert "/baud off" in (STATIC / "index.html").read_text(encoding="utf-8")
    assert "/baud off" in (STATIC / "terminal.js").read_text(encoding="utf-8")

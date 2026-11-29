"""Paquete de Lambda: versiones fijadas, disposición del zip y arranque en limpio (14.3)."""

import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import build_package

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN = ("boto3", "botocore", "google", "telnetlib3")
EXPORT = """\
annotated-types==0.8.0
    # via pydantic
blessed==1.53.0 ; sys_platform == 'win32'
pydantic==2.14.4
telnetlib3==5.0.3
PyYAML==6.0.4 ; python_version >= '3'
"""
# Se ejecuta en un intérprete aparte, con la disposición del zip (paquete y `stories/` juntos).
PROBE = """
import json, sys
sys.path.insert(0, sys.argv[1])
from telnet_tales.server import lambda_handler
def event(method, body):
    return {"rawPath": "/api/command", "headers": {"content-type": "application/json"},
            "requestContext": {"http": {"method": method, "sourceIp": "1.1.1.1"}},
            "body": body, "isBase64Encoded": False}
get = lambda_handler.handler(event("GET", None), None)
post = lambda_handler.handler(event("POST", '{"action": "login"}'), None)
print(json.dumps([lambda_handler.__file__, get["statusCode"], post["statusCode"], post["body"]]))
"""


def test_pins_keep_only_lambda_runtime_packages() -> None:
    assert build_package.pinned_requirements(EXPORT) == [
        "annotated-types==0.8.0",
        "pydantic==2.14.4",
        "PyYAML==6.0.4",
    ]


def test_pycache_and_pyc_are_not_packaged(tmp_path: Path) -> None:
    (tmp_path / "__pycache__").mkdir()
    cached, source = tmp_path / "__pycache__" / "x.py", tmp_path / "x.py"
    cached.write_text("", encoding="utf-8")
    source.write_text("", encoding="utf-8")
    assert not build_package.is_packaged(cached) and build_package.is_packaged(source)


def test_package_layout_starts_the_handler_on_a_clean_interpreter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(build_package, "BUILD", tmp_path)
    build_package.copy_project()
    env = {
        "PATH": os.environ["PATH"],
        "WEB_USER": "u",
        "WEB_PASSWORD": "p",
        "AUTH_SECRET": "s" * 32,
    }
    env["SAVES_DIR"] = str(tmp_path / "saves")
    done = subprocess.run(
        [sys.executable, "-I", "-c", PROBE, str(tmp_path)],
        env=env, capture_output=True, text=True, check=True, cwd=tmp_path,
    )  # fmt: skip
    where, get_status, post_status, body = json.loads(done.stdout)
    assert where.startswith(str(tmp_path.resolve())) and (tmp_path / "stories").is_dir()
    assert (get_status, post_status) == (405, 200) and "THE TELNET TALES BBS" in body


ZIP = ROOT / "dist" / "telnet-tales.zip"


@pytest.mark.skipif(not ZIP.exists(), reason="run `make package` first (needs PyPI once)")
def test_built_zip_has_handler_without_heavy_sdks_and_stays_small() -> None:
    with zipfile.ZipFile(ZIP) as archive:
        names = archive.namelist()
    top = {name.split("/")[0] for name in names}
    assert "telnet_tales/server/lambda_handler.py" in names and "stories" in top
    assert not top & set(FORBIDDEN) and "pydantic" in top and "yaml" in top
    assert ZIP.stat().st_size <= build_package.MAX_ZIP_BYTES

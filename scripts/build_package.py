"""Empaqueta la Lambda en `dist/telnet-tales.zip` (tarea 14.3, R13.8).

Uso: `make package`. Instala solo `pydantic` y `pyyaml` (con sus dependencias fijadas por
`uv.lock`) para arm64 de Linux, sin compilar nada, y añade `src/telnet_tales` y `stories/`.
No incluye `boto3` (viene en el runtime de Lambda) ni `google-genai` ni `telnetlib3`.
"""

import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "package"
OUTPUT = ROOT / "dist" / "telnet-tales.zip"
RUNTIME_PACKAGES = frozenset(
    {
        "pydantic",
        "pydantic-core",
        "annotated-types",
        "typing-extensions",
        "typing-inspection",
        "pyyaml",
    }
)
PLATFORM = "aarch64-manylinux2014"  # Lambda arm64 (Graviton): más barata que x86.
MAX_ZIP_BYTES = 20 * 1024 * 1024  # Muy por debajo del límite de 50 MB de Lambda.
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;]+)")
SKIPPED_PARTS = {"__pycache__"}


def pinned_requirements(exported: str) -> list[str]:
    """Versiones exactas de `uv.lock`, solo de los paquetes que necesita la Lambda."""
    pins = (PIN.match(line) for line in exported.splitlines())
    return [f"{m[1]}=={m[2]}" for m in pins if m and m[1].lower() in RUNTIME_PACKAGES]


def run(command: list[str]) -> str:
    done = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
    return done.stdout


def install_dependencies() -> None:
    exported = run(["uv", "export", "--frozen", "--no-dev", "--no-emit-project", "--no-hashes"])
    pins = pinned_requirements(exported)
    # Si falta un paquete, la Lambda arrancaría rota: mejor fallar aquí.
    if len(pins) != len(RUNTIME_PACKAGES):
        raise SystemExit(f"package: expected {len(RUNTIME_PACKAGES)} pins, got {pins}")
    requirements = BUILD.parent / "requirements.txt"
    requirements.write_text("\n".join(pins) + "\n", encoding="utf-8")
    run(
        ["uv", "pip", "install", "--target", str(BUILD), "--python-platform", PLATFORM]
        + ["--python-version", "3.12", "--only-binary", ":all:", "-r", str(requirements)]
    )


def is_packaged(path: Path) -> bool:
    return path.is_file() and not SKIPPED_PARTS & set(path.parts) and path.suffix != ".pyc"


def copy_project() -> None:
    skip = shutil.ignore_patterns(*SKIPPED_PARTS, "*.pyc")
    shutil.copytree(ROOT / "src" / "telnet_tales", BUILD / "telnet_tales", ignore=skip)
    shutil.copytree(ROOT / "stories", BUILD / "stories", ignore=skip)


def write_zip() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.unlink(missing_ok=True)
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(BUILD.rglob("*")):
            if is_packaged(path):
                archive.write(path, path.relative_to(BUILD).as_posix())
    return OUTPUT.stat().st_size


def main() -> int:
    shutil.rmtree(BUILD.parent, ignore_errors=True)
    BUILD.mkdir(parents=True)
    install_dependencies()
    copy_project()
    size = write_zip()
    sys.stdout.write(f"package: {OUTPUT} {size / 1024 / 1024:.1f} MB\n")
    return 0 if size <= MAX_ZIP_BYTES else 1


if __name__ == "__main__":
    raise SystemExit(main())

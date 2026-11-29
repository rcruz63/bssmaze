"""Herramienta de desarrollo, NO es el transporte del producto: juega en la terminal.

Llama a la fachada de sesión en el mismo proceso (sin sockets ni red) para sentir los
primeros turnos. El producto real usa Telnet (tarea 8) y el manejador Lambda (tarea 14).
Uso: `uv run python scripts/play_local.py [--saves DIR] [--seed N]`.
"""

import argparse
import asyncio
import getpass
import os
import secrets
import sys
import tempfile
from pathlib import Path

from telnet_tales.render.i18n import translate
from telnet_tales.server.auth import AuthConfig
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.file_store import FileStore
from telnet_tales.server.schema import CommandRequest, CommandResponse
from telnet_tales.server.session import handle_command
from telnet_tales.server.state import StateStore

# Credenciales por defecto SOLO para desarrollo local; el despliegue real las lee del entorno.
DEV_DEFAULTS = {"WEB_USER": "guest", "WEB_PASSWORD": "guest"}


def read(prompt: str, secret: bool = False) -> str | None:
    try:
        return getpass.getpass(prompt) if secret and sys.stdin.isatty() else input(prompt)
    except EOFError:
        return None


def show(response: CommandResponse) -> None:
    sys.stdout.write(response.output)
    sys.stdout.flush()


async def log_in(store: StateStore, ctx: SessionContext) -> str | None:
    show(await handle_command(store, CommandRequest(action="login"), ctx))
    while True:
        user = read(translate("login.user_prompt") + " ")
        password = read(translate("login.password_prompt") + " ", secret=True)
        if user is None or password is None:
            return None
        request = CommandRequest(action="login", user=user, password=password)
        response = await handle_command(store, request, ctx)
        show(response)
        if response.token:
            return response.token


async def play(store: StateStore, ctx: SessionContext) -> None:
    token = await log_in(store, ctx)
    while token is not None:
        text = read("> ")
        if text is None:
            return
        request = CommandRequest(action="command", token=token, text=text[:200])
        response = await handle_command(store, request, ctx)
        show(response)
        token = None if response.ending or not response.token else response.token


def build_context(seed: int | None) -> SessionContext:
    environ = {**DEV_DEFAULTS, "AUTH_SECRET": secrets.token_hex(16), **os.environ}
    new_seed = (lambda: seed) if seed is not None else (lambda: secrets.randbits(32))
    dev_mode = environ.get("TELNET_TALES_DEV") == "1"  # `/drop` fuerza la caída de portadora.
    if dev_mode:
        sys.stderr.write("[dev] TELNET_TALES_DEV=1: the /drop command forces a carrier drop.\n")
    return SessionContext(
        story=load_default_story(),
        auth=AuthConfig.from_env(environ),
        new_seed=new_seed,
        dev_mode=dev_mode,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Play The Telnet Tales locally (dev tool).")
    parser.add_argument("--saves", type=Path, default=Path(tempfile.gettempdir()) / "telnet_tales")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()
    sys.stderr.write("[dev] local runner: no network. Default login: guest / guest\n")
    asyncio.run(play(FileStore(args.saves), build_context(args.seed)))


if __name__ == "__main__":
    main()

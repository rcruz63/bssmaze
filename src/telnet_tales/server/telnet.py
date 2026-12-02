"""Servidor Telnet local (tarea 8, ADR 0003): transporte fino sobre la fachada de sesión.

Solo escucha en 127.0.0.1: es para desarrollo y para el vídeo, nunca se despliega (ADR 0010).
Uso: `uv run python -m telnet_tales.server.telnet --port 2323 --baud 2400 [--raw]`.
"""

import argparse
import asyncio
import os
import secrets
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import cast

import telnetlib3

from telnet_tales.render.i18n import translate
from telnet_tales.render.throttle import Sleep, parse_baud
from telnet_tales.server.auth import AuthConfig
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.file_store import FileStore
from telnet_tales.server.line_call import LineChannel, run_call
from telnet_tales.server.modem_banner import connect_banner
from telnet_tales.server.raw_channel import RawChannel
from telnet_tales.server.state import StateStore
from telnet_tales.server.telnet_channel import TelnetChannel, as_telnet_streams

LOOPBACK = "127.0.0.1"  # Dirección explícita y fija: nunca 0.0.0.0 (G4).
DEFAULT_PORT = 2323
DEFAULT_MAX_SESSIONS = 4
DEFAULT_IDLE_SECONDS = 120.0
# `nc` no negocia: sin tope, telnetlib3 espera 4 s antes de mostrar el banner.
CONNECT_WAIT_SECONDS = 0.3
# Credenciales por defecto SOLO para desarrollo local; se avisa por stderr al arrancar.
DEV_MODE_VARIABLE = "TELNET_TALES_DEV"  # =1 habilita `/drop` para sentir la caída de portadora.
DEV_DEFAULTS = {"WEB_USER": "guest", "WEB_PASSWORD": "guest"}


class TelnetService:
    """Un `shell` de telnetlib3 con tope de sesiones y tiempo de inactividad (R7.3)."""

    def __init__(
        self,
        store: StateStore,
        ctx: SessionContext,
        baud: int,
        max_sessions: int = DEFAULT_MAX_SESSIONS,
        idle_seconds: float = DEFAULT_IDLE_SECONDS,
    ) -> None:
        self.raw = False  # `--raw`: sin negociación Telnet, para `nc`.
        self._store, self._ctx, self._baud = store, ctx, baud
        self._max_sessions, self.idle_seconds = max_sessions, idle_seconds
        self.sleep: Sleep = asyncio.sleep  # Inyectable: los tests usan un reloj falso.
        self._active = 0

    def _channel(self, reader: object, writer: object) -> LineChannel:
        if self.raw:
            args = (cast(asyncio.StreamReader, reader), cast(asyncio.StreamWriter, writer))
            return RawChannel(*args, self._baud, self.idle_seconds, self.sleep)
        telnet_reader, telnet_writer = as_telnet_streams(reader, writer)
        return TelnetChannel(
            telnet_reader, telnet_writer, self._baud, self.idle_seconds, self.sleep
        )

    async def shell(self, reader: object, writer: object) -> None:
        channel = self._channel(reader, writer)
        await channel.write(connect_banner(self._baud))  # Primera línea, antes de todo.
        if self._active >= self._max_sessions:
            await channel.write(translate("login.busy") + "\r\n")
            return channel.close()
        self._active += 1
        try:
            if self.raw:  # Aviso visible: sin negociación el terminal del cliente muestra la clave.
                await channel.write(f"[{translate('login.raw_note')}]\r\n")
            await run_call(self._store, self._ctx, channel)
        finally:
            self._active -= 1
            channel.close()


async def start_raw_server(service: TelnetService, port: int) -> asyncio.Server:
    # Sin telnetlib3: ni un solo byte de negociación sale al cliente (`nc`).
    return await asyncio.start_server(service.shell, host=LOOPBACK, port=port)


async def start_server(service: TelnetService, port: int) -> telnetlib3.Server:
    # `line_mode=True`: el cliente edita la línea; `encoding=False`: los bytes los pone `render`.
    return await telnetlib3.create_server(
        host=LOOPBACK,
        port=port,
        shell=service.shell,
        encoding=False,
        line_mode=True,
        cols=80,
        connect_maxwait=CONNECT_WAIT_SECONDS,
        timeout=int(service.idle_seconds) + 5,
    )


def build_context(environ: Mapping[str, str], seed: int | None) -> SessionContext:
    values = {**DEV_DEFAULTS, "AUTH_SECRET": secrets.token_hex(16), **environ}
    new_seed = (lambda: seed) if seed is not None else (lambda: secrets.randbits(32))
    dev_mode = values.get(DEV_MODE_VARIABLE) == "1"  # Solo el arranque local lo enciende.
    return SessionContext(
        story=load_default_story(),
        auth=AuthConfig.from_env(values),
        new_seed=new_seed,
        dev_mode=dev_mode,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local Telnet server for The Telnet Tales.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--baud", type=parse_baud, default=2400, help="0 or off = no pacing")
    parser.add_argument("--saves", type=Path, default=Path(tempfile.gettempdir()) / "telnet_tales")
    parser.add_argument("--max-sessions", type=int, default=DEFAULT_MAX_SESSIONS)
    parser.add_argument("--idle", type=float, default=DEFAULT_IDLE_SECONDS)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--raw", action="store_true", help="no Telnet negotiation (for nc)")
    return parser.parse_args(argv)


async def serve(args: argparse.Namespace) -> None:
    ctx = build_context(os.environ, args.seed)
    service = TelnetService(FileStore(args.saves), ctx, args.baud, args.max_sessions, args.idle)
    service.raw = args.raw
    start = start_raw_server if args.raw else start_server
    server = await start(service, args.port)
    if ctx.dev_mode:
        sys.stderr.write("[dev] TELNET_TALES_DEV=1: the /drop command forces a carrier drop.\n")
    if args.raw:
        sys.stderr.write("[dev] raw mode: no Telnet negotiation; the client echoes the password.\n")
    sys.stderr.write(
        f"[dev] telnet on {LOOPBACK}:{args.port} at {args.baud} baud (0 = off). "
        "Local only. Default login guest / guest unless WEB_USER and WEB_PASSWORD are set.\n"
    )
    await server.wait_closed()


def main() -> None:
    try:
        asyncio.run(serve(parse_args()))
    except KeyboardInterrupt:
        sys.stderr.write("[dev] telnet server stopped\n")


if __name__ == "__main__":
    main()

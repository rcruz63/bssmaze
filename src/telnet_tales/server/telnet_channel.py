"""Canal de líneas sobre un socket Telnet: eco, CRLF, tiempo de inactividad y ritmo de baudios."""

import asyncio
from typing import cast

from telnetlib3 import TelnetReader, TelnetWriter
from telnetlib3.telopt import ECHO, WILL, WONT

from telnet_tales.render.throttle import Sleep, write_paced

LINE_END = b"\r\n\x00"


class TelnetChannel:
    """Cumple `LineChannel`. Solo mueve bytes: el formato sale de la fachada y `render`."""

    def __init__(
        self,
        reader: TelnetReader,
        writer: TelnetWriter,
        baud: int,
        idle_seconds: float,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._reader = reader
        self._writer = writer
        self._baud = baud
        self._idle = idle_seconds
        self._sleep = sleep

    async def _send(self, chunk: bytes) -> None:
        self._writer.write(chunk)
        await self._writer.drain()

    async def write(self, text: str) -> None:
        await write_paced(self._send, text.encode("utf-8"), self._baud, self._sleep)

    async def read_line(self, secret: bool = False) -> str | None:
        """None si el cliente cuelga o calla más del tiempo permitido (R7.3)."""
        if secret:
            self._writer.iac(WILL, ECHO)  # El servidor "hará" el eco: el cliente deja de pintar.
        try:
            raw = await asyncio.wait_for(self._reader.readline(), self._idle)
        except TimeoutError:
            return None
        finally:
            if secret:
                self._writer.iac(WONT, ECHO)
        if not raw:
            return None
        if secret:
            await self._send(b"\r\n")  # Sin eco del cliente, el salto de línea lo ponemos nosotros.
        return bytes(raw).rstrip(LINE_END).decode("utf-8", errors="replace")

    def close(self) -> None:
        self._writer.close()


def as_telnet_streams(reader: object, writer: object) -> tuple[TelnetReader, TelnetWriter]:
    # Con `encoding=False` telnetlib3 entrega las variantes de bytes; la unión es solo de la API.
    return cast(TelnetReader, reader), cast(TelnetWriter, writer)

"""Canal de líneas en bruto para `nc`: sin negociación Telnet, sin bytes IAC (0xFF)."""

import asyncio

from telnet_tales.render.throttle import Sleep, write_paced

LINE_END = b"\r\n\x00"


class RawChannel:
    """Cumple `LineChannel`. `nc` no es cliente Telnet: pinta los bytes IAC como basura."""

    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        baud: int,
        idle_seconds: float,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._reader, self._writer = reader, writer
        self._baud, self._idle, self._sleep = baud, idle_seconds, sleep

    async def _send(self, chunk: bytes) -> None:
        self._writer.write(chunk)
        await self._writer.drain()

    async def write(self, text: str) -> None:
        await write_paced(self._send, text.encode("utf-8"), self._baud, self._sleep)

    async def read_line(self, secret: bool = False) -> str | None:
        """Sin negociación no se puede ocultar la clave: `secret` no hace nada aquí."""
        try:
            raw = await asyncio.wait_for(self._reader.readline(), self._idle)
        except (TimeoutError, ValueError, ConnectionError):
            return None  # Silencio, línea desmesurada o corte: se cuelga igual que en Telnet.
        return bytes(raw).rstrip(LINE_END).decode("utf-8", errors="replace") if raw else None

    def close(self) -> None:
        self._writer.close()

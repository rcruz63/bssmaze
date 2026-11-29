"""Contrato mínimo de un transporte con conexión viva (R7.5).

Solo lo usa el adaptador Telnet local (tarea 8). El manejador Lambda no lo necesita:
recibe y devuelve un cuerpo HTTP. Un transporte mueve bytes; no decide nada del juego.
"""

from typing import Protocol


class Transport(Protocol):
    async def read_line(self) -> str | None:
        """Una línea del jugador sin salto final, o None si el otro extremo colgó."""
        ...

    async def write_bytes(self, data: bytes) -> None: ...

    async def close(self) -> None: ...

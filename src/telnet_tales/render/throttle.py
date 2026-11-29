"""Ritmo de baudios: solo capa de salida; el motor y el narrador no saben que existe (R6.4)."""

from collections.abc import Awaitable, Callable

BITS_PER_BYTE = 10  # 8N1 en una línea serie: 8 datos + inicio + parada.
CHUNKS_PER_SECOND = 10  # Un trozo dura ~0,1 s: fluido a la vista y pocas pausas del reloj.
OFF_VALUES = frozenset({"0", "off"})

Sleep = Callable[[float], Awaitable[None]]
Send = Callable[[bytes], Awaitable[None]]


def parse_baud(text: str) -> int:
    """`0` y `off` desactivan el ritmo; cualquier otra cosa debe ser un entero no negativo."""
    value = 0 if text.strip().lower() in OFF_VALUES else int(text)
    if value < 0:
        raise ValueError("baud must be 0 (off) or positive")
    return value


def bytes_per_second(baud: int) -> float:
    """0 baudios significa sin límite; se devuelve 0.0 y el escritor no espera."""
    return baud / BITS_PER_BYTE


def chunk_size(baud: int) -> int:
    return max(1, round(bytes_per_second(baud) / CHUNKS_PER_SECOND))


def split_chunks(data: bytes, size: int) -> list[bytes]:
    return [data[start : start + size] for start in range(0, len(data), size)]


async def write_paced(send: Send, data: bytes, baud: int, sleep: Sleep) -> None:
    """Envía por trozos y espera `len(trozo)/bps` tras cada uno: nunca supera la velocidad
    de línea en más de un trozo. `sleep` se inyecta para que los tests usen un reloj falso."""
    if baud <= 0:
        await send(data)
        return
    rate = bytes_per_second(baud)
    for chunk in split_chunks(data, chunk_size(baud)):
        await send(chunk)
        await sleep(len(chunk) / rate)

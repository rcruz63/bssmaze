"""Pruebas del ritmo de baudios con reloj falso: nunca duermen de verdad (P10)."""

import asyncio

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.render.throttle import bytes_per_second, chunk_size, parse_baud, write_paced


class FakeLine:
    """Registra lo enviado y el tiempo simulado acumulado."""

    def __init__(self) -> None:
        self.sent: list[bytes] = []
        self.elapsed = 0.0

    async def send(self, data: bytes) -> None:
        self.sent.append(data)

    async def sleep(self, seconds: float) -> None:
        self.elapsed += seconds


def run_paced(data: bytes, baud: int) -> FakeLine:
    line = FakeLine()
    asyncio.run(write_paced(line.send, data, baud, line.sleep))
    return line


def test_2400_baud_is_240_bytes_per_second() -> None:
    assert bytes_per_second(2400) == 240.0
    assert chunk_size(2400) == 24


def test_parse_baud_accepts_off_and_numbers() -> None:
    assert parse_baud("off") == 0 and parse_baud("0") == 0 and parse_baud("9600") == 9600
    with pytest.raises(ValueError):
        parse_baud("-5")


def test_zero_baud_sends_everything_at_once_without_waiting() -> None:
    line = run_paced(b"x" * 1000, 0)
    assert line.sent == [b"x" * 1000] and line.elapsed == 0.0


@settings(max_examples=100, deadline=None)
@given(data=st.binary(max_size=2000), baud=st.integers(min_value=50, max_value=115200))
def test_p10_delay_is_proportional_and_bytes_are_unchanged(data: bytes, baud: int) -> None:
    # P10: los trozos unidos son los bytes originales y el retardo total es largo / bps.
    line = run_paced(data, baud)
    assert b"".join(line.sent) == data
    assert line.elapsed == pytest.approx(len(data) / bytes_per_second(baud))
    assert all(len(chunk) <= chunk_size(baud) for chunk in line.sent)


@settings(max_examples=100, deadline=None)
@given(data=st.binary(min_size=1, max_size=2000), baud=st.integers(min_value=50, max_value=115200))
def test_p10_never_exceeds_line_rate_by_more_than_one_chunk(data: bytes, baud: int) -> None:
    sent_at_send: list[tuple[float, int]] = []
    line = FakeLine()

    async def send(chunk: bytes) -> None:
        total = sum(map(len, line.sent)) + len(chunk)
        sent_at_send.append((line.elapsed, total))
        await line.send(chunk)

    asyncio.run(write_paced(send, data, baud, line.sleep))
    rate = bytes_per_second(baud)
    assert all(total <= rate * elapsed + chunk_size(baud) + 1e-6 for elapsed, total in sent_at_send)

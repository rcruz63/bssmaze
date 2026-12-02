"""Canal Telnet: vuelve a la columna 0 antes de escribir tras una línea del cliente."""

import asyncio
import re
from typing import Any, cast

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.modem_banner import connect_banner
from telnet_tales.server.telnet import LOOPBACK, TelnetService
from telnet_tales.server.telnet_channel import TelnetChannel
from tests.server.test_telnet import (
    CTX,
    make_service,
    no_sleep,
    running,
    running_raw,
    sync,
)


class FakeReader:
    def __init__(self, lines: list[bytes]) -> None:
        self._lines = list(lines)

    async def readline(self) -> bytes:
        return self._lines.pop(0) if self._lines else b""


class FakeWriter:
    def __init__(self) -> None:
        self.sent: list[bytes] = []

    def write(self, data: bytes) -> None:
        self.sent.append(data)

    async def drain(self) -> None:
        return None

    def iac(self, *_: object) -> None:
        return None

    def close(self) -> None:
        return None


def make_channel(lines: list[bytes]) -> tuple[TelnetChannel, FakeWriter]:
    writer = FakeWriter()
    channel = TelnetChannel(cast(Any, FakeReader(lines)), cast(Any, writer), 0, 5.0, no_sleep)
    return channel, writer


@sync
async def test_first_write_after_a_client_line_starts_with_carriage_return() -> None:
    channel, writer = make_channel([b"guest\r\n"])
    await channel.write("Username: ")
    await channel.read_line()
    await channel.write("Password: ")
    await channel.write("more")
    assert writer.sent == [b"Username: ", b"\rPassword: ", b"more"]


@sync
async def test_no_carriage_return_after_a_secret_line() -> None:
    channel, writer = make_channel([b"hunter22\r\n"])
    await channel.read_line(secret=True)
    await channel.write("Welcome")
    assert writer.sent[-1] == b"Welcome"


# P14 sigue igual: solo el canal Telnet añade el `\r`; la propiedad cubre cualquier guion.
@settings(max_examples=100, deadline=None)
@given(st.lists(st.text(alphabet="abc 123", min_size=1, max_size=20), min_size=1, max_size=8))
def test_every_write_after_a_client_line_starts_with_carriage_return(lines: list[str]) -> None:
    async def scenario() -> list[bytes]:
        channel, writer = make_channel([f"{line}\r\n".encode() for line in lines])
        for _ in lines:
            await channel.read_line()
            await channel.write("> ")
        return writer.sent

    sent = asyncio.run(scenario())
    assert sent and all(chunk == b"\r> " for chunk in sent)


@sync
async def test_transcript_over_loopback_has_no_wide_lines() -> None:
    async with running(make_service()) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        await asyncio.wait_for(reader.readuntil(b"Username: "), 5)
        writer.write(b"sysop\r\nhunter22\r\nana\r\n1\r\nlook\r\nquit\r\n")
        data = await asyncio.wait_for(reader.read(), 10)
        writer.close()
    assert data.startswith(b"\rPassword: ")  # Tras el usuario, el prompt vuelve a la columna 0.
    data = re.sub(rb"\xff[\xfb-\xfe].", b"", data)  # Negociación IAC (WILL/WONT ECHO).
    plain = re.sub(rb"\x1b\[[0-9;]*m", b"", data).decode("utf-8")
    assert all(len(line.strip("\r")) <= 80 for line in plain.split("\n"))


@sync
async def test_raw_mode_is_unchanged_and_has_no_iac_byte() -> None:
    service = TelnetService(MemoryStore(), CTX, 0)
    service.raw, service.sleep = True, no_sleep
    async with running_raw(service) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        writer.write(b"sysop\r\nhunter22\r\nana\r\n1\r\nquit\r\n")
        data = await asyncio.wait_for(reader.read(), 10)
        writer.close()
    assert data.startswith(connect_banner(0).encode()) and b"\xff" not in data
    assert b"\r>" not in data  # Raw no recibe `\r` extra antes de los prompts.

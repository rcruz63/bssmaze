"""Caída de portadora por Telnet real en loopback: el servidor cuelga y la reconexión retoma."""

import asyncio
import dataclasses

from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.telnet import LOOPBACK, TelnetService
from tests.server.test_telnet import ANSI, CTX, no_sleep, read_until, running, sync

WALK = [b"ana", b"1", b"go north", b"take lantern", b"go down", b"go east", b"go north"]


async def log_in(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    await read_until(reader, b"Username: ")
    writer.write(b"sysop\r\n")
    await read_until(reader, b"Password: ")
    writer.write(b"hunter22\r\n")
    await read_until(reader, b"> ")


async def say(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, text: bytes) -> bytes:
    writer.write(text + b"\r\n")
    return await read_until(reader, b"> ")


@sync
async def test_forced_drop_closes_the_socket_and_a_new_call_resumes_the_fight() -> None:
    ctx = dataclasses.replace(CTX, force_drop=True)
    service = TelnetService(MemoryStore(), ctx, 0, 4, 30.0)
    service.sleep = no_sleep
    async with running(service) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        await log_in(reader, writer)
        for command in WALK:
            await say(reader, writer, command)
        writer.write(b"attack\r\n")
        tail = ANSI.sub(b"", await asyncio.wait_for(reader.read(), 5))  # Hasta el cierre.
        assert b"+++ATH0" in tail and b"NO CARRIER" in tail and reader.at_eof()
        writer.close()
        again, writer = await asyncio.open_connection(LOOPBACK, port)
        await log_in(again, writer)
        await say(again, writer, b"ana")
        resumed = ANSI.sub(b"", await say(again, writer, b"1"))
        assert b"Carrier restored. Round 1" in resumed
        writer.close()

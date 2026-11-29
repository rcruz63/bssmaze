"""Integración Telnet por loopback (tarea 8.3): sin red externa y con puerto libre."""

import asyncio
import functools
import re
from collections.abc import AsyncIterator, Callable, Coroutine
from contextlib import asynccontextmanager

import pytest

from telnet_tales.render.throttle import bytes_per_second
from telnet_tales.server.auth import AuthConfig
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.telnet import LOOPBACK, TelnetService, start_server

ANSI = re.compile(rb"\x1b\[[0-9;]*m")
AUTH = AuthConfig(user="sysop", password="hunter22", secret="k" * 32)
CTX = SessionContext(story=load_default_story(), auth=AUTH, new_seed=lambda: 7)


def sync[**P](test: Callable[P, Coroutine[None, None, None]]) -> Callable[P, None]:
    """El repo no tiene plugin async (sin dependencias nuevas): cada prueba usa su bucle."""

    @functools.wraps(test)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> None:
        asyncio.run(test(*args, **kwargs))

    return wrapper


async def no_sleep(seconds: float) -> None:
    return None


@asynccontextmanager
async def running(service: TelnetService) -> AsyncIterator[int]:
    server = await start_server(service, 0)  # Puerto 0: el sistema elige uno libre.
    assert server.sockets is not None
    host, port = server.sockets[0].getsockname()[:2]
    assert host == LOOPBACK
    try:
        yield int(port)
    finally:
        server.close()
        await server.wait_closed()


def make_service(max_sessions: int = 4, idle_seconds: float = 30.0) -> TelnetService:
    service = TelnetService(MemoryStore(), CTX, 0, max_sessions, idle_seconds)
    service.sleep = no_sleep
    return service


async def read_until(reader: asyncio.StreamReader, marker: bytes) -> bytes:
    return await asyncio.wait_for(reader.readuntil(marker), 5)


@sync
async def test_full_call_over_loopback_with_password_echo_off() -> None:
    async with running(make_service()) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        assert b"THE TELNET TALES BBS" in await read_until(reader, b"Username: ")
        writer.write(b"sysop\r\n")
        prompt = await read_until(reader, b"Password: ")
        negotiation = await asyncio.wait_for(reader.readexactly(3), 5)
        assert prompt.endswith(b"Password: ")
        assert negotiation == b"\xff\xfb\x01"  # IAC WILL ECHO: el cliente no pinta la clave.
        writer.write(b"hunter22\r\n")
        await read_until(reader, b"Enter your handle:")
        writer.write(b"ana\r\n")
        await read_until(reader, b"Your choice:")
        writer.write(b"1\r\n")
        await read_until(reader, b"Exits: north")
        writer.write(b"quit\r\n")
        tail = await asyncio.wait_for(reader.read(), 5)
        assert b"NO CARRIER" in ANSI.sub(b"", tail)
        writer.close()


@sync
async def test_bad_login_is_denied_and_prompts_again() -> None:
    async with running(make_service()) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        await read_until(reader, b"Username: ")
        writer.write(b"x\r\n")
        await read_until(reader, b"Password: ")
        writer.write(b"y\n")  # `nc` manda solo LF: también vale.
        assert b"ACCESS DENIED" in await read_until(reader, b"Username: ")
        writer.close()


@sync
async def test_session_cap_refuses_extra_callers() -> None:
    async with running(make_service(max_sessions=1)) as port:
        first_reader, first = await asyncio.open_connection(LOOPBACK, port)
        await read_until(first_reader, b"Username: ")  # La primera sesión ya ocupa el cupo.
        reader, second = await asyncio.open_connection(LOOPBACK, port)
        refused = await asyncio.wait_for(reader.read(), 5)
        assert b"line busy" in refused
        first.close()
        second.close()


@sync
async def test_idle_caller_is_cut_off() -> None:
    async with running(make_service(idle_seconds=0.1)) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        await read_until(reader, b"Username: ")
        rest = await asyncio.wait_for(reader.read(), 5)  # Calla: el servidor cuelga solo.
        assert reader.at_eof() and b"NO CARRIER" not in rest
        writer.close()


@pytest.mark.parametrize("baud", [2400, 9600])
@sync
async def test_banner_is_paced_at_the_given_baud(baud: int) -> None:
    delays: list[float] = []

    async def record(seconds: float) -> None:
        delays.append(seconds)

    service = TelnetService(MemoryStore(), CTX, baud=baud)
    service.sleep = record
    async with running(service) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        banner = await read_until(reader, b"Username: ")
        writer.close()
    assert sum(delays) == pytest.approx(len(banner) / bytes_per_second(baud), rel=0.05)

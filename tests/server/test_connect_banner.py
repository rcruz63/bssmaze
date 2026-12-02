"""Banner `CONNECT <baud>` del Telnet local: primera línea en ambos modos, ausente en Lambda."""

import asyncio

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.server.lambda_handler import handle_event
from telnet_tales.server.lambda_runtime import Runtime
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.modem_banner import connect_banner
from telnet_tales.server.telnet import LOOPBACK
from tests.server.test_telnet import CTX, make_service, running, running_raw, sync


def test_banner_names_the_configured_baud() -> None:
    assert connect_banner(2400) == "CONNECT 2400\r\n"
    assert connect_banner(0) == "CONNECT\r\n"


@settings(max_examples=100, deadline=None)
@given(st.integers(min_value=1, max_value=10**6))
def test_any_positive_baud_gives_connect_baud(baud: int) -> None:
    assert connect_banner(baud) == f"CONNECT {baud}\r\n"


@sync
async def test_banner_is_first_line_in_raw_mode() -> None:
    service = make_service()
    service.raw = True
    async with running_raw(service) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        first = await asyncio.wait_for(reader.readuntil(b"\r\n"), 5)
        writer.close()
    assert first == b"CONNECT\r\n" and b"\xff" not in first


@sync
async def test_banner_is_first_line_in_negotiating_mode() -> None:
    async with running(make_service()) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        first = await asyncio.wait_for(reader.readuntil(b"\r\n"), 5)
        writer.close()
    # Los bytes IAC de la negociación van antes; el texto visible empieza por el banner.
    assert first.endswith(b"CONNECT\r\n") and first.removesuffix(b"CONNECT\r\n").startswith(b"\xff")


@sync
async def test_banner_uses_the_paced_baud() -> None:
    service = make_service()
    service.raw, service._baud = True, 2400
    async with running_raw(service) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        first = await asyncio.wait_for(reader.readuntil(b"\r\n"), 5)
        writer.close()
    assert first == b"CONNECT 2400\r\n"


def test_lambda_handler_never_sends_the_banner() -> None:
    event = {
        "rawPath": "/api/command",
        "headers": {"content-type": "application/json"},
        "requestContext": {"http": {"method": "POST", "sourceIp": "10.0.0.1"}},
        "body": '{"action": "login"}',
    }
    body = handle_event(event, Runtime(MemoryStore(), CTX))["body"]
    assert "CONNECT" not in body

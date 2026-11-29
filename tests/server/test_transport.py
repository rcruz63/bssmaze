"""El Protocol `Transport` se puede cumplir con un doble mínimo (R7.5)."""

import asyncio

from telnet_tales.server.transport import Transport


class FakeTransport:
    def __init__(self, lines: list[str]) -> None:
        self.lines, self.written, self.closed = list(lines), b"", False

    async def read_line(self) -> str | None:
        return self.lines.pop(0) if self.lines else None

    async def write_bytes(self, data: bytes) -> None:
        self.written += data

    async def close(self) -> None:
        self.closed = True


async def echo_once(transport: Transport) -> None:
    line = await transport.read_line()
    await transport.write_bytes((line or "").encode())
    await transport.close()


def test_fake_transport_satisfies_the_protocol() -> None:
    fake = FakeTransport(["hi"])
    asyncio.run(echo_once(fake))
    assert fake.written == b"hi" and fake.closed

"""Una llamada por líneas sobre cualquier canal de texto: login, alias y juego (R7.1).

Solo mueve texto entre un `LineChannel` y la fachada `handle_command`; no formatea nada:
los bytes salen de `render/pipeline.py` dentro de la fachada.
"""

from typing import Protocol

from telnet_tales.render.i18n import translate
from telnet_tales.server.context import SessionContext
from telnet_tales.server.schema import CommandRequest, CommandResponse
from telnet_tales.server.session import handle_command
from telnet_tales.server.state import StateStore

MAX_LINE_CHARS = 200  # Mismo tope que el texto libre del jugador (R5.4).


class LineChannel(Protocol):
    async def write(self, text: str) -> None: ...

    async def read_line(self, secret: bool = False) -> str | None:
        """Una línea sin fin de línea, o None si el cliente colgó o se agotó el tiempo."""
        ...

    def close(self) -> None: ...


async def ask(channel: LineChannel, prompt: str, secret: bool) -> str | None:
    await channel.write(prompt)
    return await channel.read_line(secret)


async def log_in(store: StateStore, ctx: SessionContext, channel: LineChannel) -> str | None:
    await channel.write((await handle_command(store, CommandRequest(action="login"), ctx)).output)
    while True:
        user = await ask(channel, translate("login.user_prompt") + " ", secret=False)
        password = (
            None
            if user is None
            else await ask(channel, translate("login.password_prompt") + " ", secret=True)
        )
        if user is None or password is None:
            return None
        request = CommandRequest(action="login", user=user, password=password)
        response = await handle_command(store, request, ctx)
        await channel.write(response.output)
        if response.token:
            return response.token


async def send_command(
    store: StateStore, ctx: SessionContext, token: str, text: str
) -> CommandResponse:
    request = CommandRequest(action="command", token=token, text=text[:MAX_LINE_CHARS])
    return await handle_command(store, request, ctx)


async def run_call(store: StateStore, ctx: SessionContext, channel: LineChannel) -> None:
    token = await log_in(store, ctx, channel)
    while token is not None:
        text = await ask(channel, "> ", secret=False)
        if text is None:
            return
        response = await send_command(store, ctx, token, text)
        await channel.write(response.output)
        token = None if response.ending or not response.token else response.token

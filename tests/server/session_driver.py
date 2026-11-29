"""Cliente de pruebas de la fachada: reloj falso, semilla fija y almacén en memoria."""

import asyncio
import itertools
from collections.abc import Iterable

from telnet_tales.server.auth import AuthConfig
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.schema import CommandRequest, CommandResponse
from telnet_tales.server.session import handle_command
from telnet_tales.server.state import StateStore

AUTH = AuthConfig(user="sysop", password="hunter22", secret="k" * 32)
STORY = load_default_story()


class Driver:
    """Una llamada: guarda el último token como lo haría el navegador."""

    def __init__(
        self,
        store: StateStore | None = None,
        call_limit: int = 40,
        client_id: str = "ip",
    ) -> None:
        self.store: StateStore = store if store is not None else MemoryStore()
        self.clock = itertools.count(1_000_000)  # Cada lectura avanza un segundo.
        self.token: str | None = None
        self.ctx = SessionContext(
            story=STORY,
            auth=AUTH,
            client_id=client_id,
            now=lambda: float(next(self.clock)),
            new_seed=lambda: 7,
            call_limit=call_limit,
            drop_chance=None,  # Las pruebas fuerzan la caída a mano.
        )

    def send(self, request: CommandRequest) -> CommandResponse:
        response = asyncio.run(handle_command(self.store, request, self.ctx))
        self.token = response.token or self.token
        return response

    def login(self, user: str = "sysop", password: str = "hunter22") -> CommandResponse:
        return self.send(CommandRequest(action="login", user=user, password=password))

    def say(self, text: str) -> CommandResponse:
        return self.send(CommandRequest(action="command", token=self.token, text=text))

    def run(self, script: Iterable[str]) -> list[CommandResponse]:
        return [self.say(text) for text in script]

    def finish_fight(self, handle: str = "ana") -> list[CommandResponse]:
        """Ataca hasta que el motor da el combate por acabado (lee el guardado, no la pantalla)."""
        responses: list[CommandResponse] = []
        while (saved := self.store.load(handle)) is not None and saved.state.combat is not None:
            responses.append(self.say("attack"))
        return responses

    def enter_game(self, handle: str = "ana") -> CommandResponse:
        self.login()
        self.say(handle)
        return self.say("1")

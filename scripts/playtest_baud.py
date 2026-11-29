"""Juega la historia completa por el camino ganador y mide bytes y tiempo a 2400 y 9600 baudios.

Uso: `uv run python scripts/playtest_baud.py`. Todo en proceso, sin red y sin esperas reales:
el tiempo es el que tardaría una línea serie (10 bits por byte), como en `render/throttle.py`.
"""

import asyncio
import sys
from dataclasses import dataclass, field, replace

from telnet_tales.server.auth import AuthConfig
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.schema import CommandRequest
from telnet_tales.server.session import handle_command

BITS_PER_BYTE = 10  # 8 de datos, arranque y parada.
BAUD_RATES = (2400, 9600)
WIN_PATH = ("go north", "take lantern", "go down", "go east")
AFTER_SKELETON = ("take iron key", "go north", "go north")
AFTER_GHOST = ("go exit",)
AUTH = AuthConfig(user="guest", password="guest", secret="k" * 32)


@dataclass
class Playtest:
    store: MemoryStore
    ctx: SessionContext
    token: str | None = None
    sizes: list[tuple[str, int]] = field(default_factory=list)
    ended: bool = False

    def send(self, label: str, request: CommandRequest) -> None:
        reply = asyncio.run(handle_command(self.store, request, self.ctx))
        self.token = reply.token or self.token
        self.ended = reply.ending
        self.sizes.append((label, len(reply.output.encode("utf-8"))))

    def say(self, text: str) -> None:
        self.send(text, CommandRequest(action="command", token=self.token, text=text))

    def fight(self) -> None:
        while (saved := self.store.load("ANA")) is not None and saved.state.combat is not None:
            self.say("attack")

    def log_in(self) -> None:
        self.send("title screen", CommandRequest(action="login"))
        credentials = CommandRequest(action="login", user="guest", password="guest")
        self.send("login", credentials)

    def play(self) -> bool:
        self.log_in()
        for text in ("ANA", "1", *WIN_PATH):
            self.say(text)
        self.fight()
        for text in AFTER_SKELETON:
            self.say(text)
        self.fight()
        for text in AFTER_GHOST:
            self.say(text)
        return self.ended and self.store.load("ANA") is None


def new_playtest(seed: int) -> Playtest:
    ctx = SessionContext(story=load_default_story(), auth=AUTH, new_seed=lambda: seed)
    return Playtest(store=MemoryStore(), ctx=replace(ctx, drop_chance=None))


def seconds(total_bytes: int, baud: int) -> float:
    return total_bytes * BITS_PER_BYTE / baud


def report(test: Playtest) -> list[str]:
    sizes = test.sizes
    total = sum(size for _, size in sizes)
    intro = sum(size for _, size in sizes[:4])  # Título, login, alias con menú y primera sala.
    rows = [f"{'step':<14}{'bytes':>7}"] + [f"{name[:14]:<14}{size:>7}" for name, size in sizes]
    for baud in BAUD_RATES:
        rows.append(
            f"{baud} baud: intro {seconds(intro, baud):.1f}s, total {total} bytes"
            f" = {seconds(total, baud):.0f}s"
        )
    return rows


def first_winning_seed() -> int:
    return next(seed for seed in range(200) if new_playtest(seed).play())


def main() -> int:
    test = new_playtest(first_winning_seed())
    test.play()
    print("\n".join(report(test)))  # noqa: T201 - es una herramienta de línea de órdenes.
    return 0


if __name__ == "__main__":
    sys.exit(main())

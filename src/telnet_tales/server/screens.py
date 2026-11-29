"""Pantallas BBS como modelos de vista: banner, boletines y menú (R8.1)."""

from telnet_tales.render.i18n import Locale, translate
from telnet_tales.render.pipeline import Block, Box
from telnet_tales.render.theme import Role
from telnet_tales.server.reply import line

BULLETIN_KEYS = ("bulletin.1", "bulletin.2")


def login_screen(locale: Locale) -> tuple[Block, ...]:
    return (Box(role=Role.TITLE, text=translate("login.banner", locale)),)


def handle_prompt(locale: Locale) -> tuple[Block, ...]:
    return (line("login.welcome", locale, Role.SYSTEM), line("login.handle_prompt", locale))


def bulletins(locale: Locale) -> Block:
    text = "\n".join(translate(key, locale) for key in BULLETIN_KEYS)
    return Box(role=Role.SYSTEM, text=text, title=translate("bulletin.title", locale))


def menu(locale: Locale) -> tuple[Block, ...]:
    return (
        line("menu.title", locale, Role.TITLE),
        line("menu.play", locale),
        line("menu.quit", locale),
        line("menu.prompt", locale, Role.SYSTEM),
    )


def welcome(locale: Locale) -> tuple[Block, ...]:
    return (bulletins(locale), *menu(locale))

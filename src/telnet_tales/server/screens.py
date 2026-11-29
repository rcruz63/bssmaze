"""Pantallas BBS como modelos de vista: banner, boletines y menú (R8.1)."""

from telnet_tales.render.i18n import Locale, translate
from telnet_tales.render.pipeline import Block, Box
from telnet_tales.render.theme import Role
from telnet_tales.server.reply import line

BULLETIN_KEYS = ("bulletin.1", "bulletin.2")


def login_screen(locale: Locale) -> tuple[Block, ...]:
    return (Box(role=Role.TITLE, text=translate("login.banner", locale)),)


def handle_prompt(locale: Locale) -> tuple[Block, ...]:
    hint = line("login.help_hint", locale, Role.SYSTEM)
    return (line("login.welcome", locale, Role.SYSTEM), hint, line("login.handle_prompt", locale))


def handle_retry(locale: Locale, problem: str) -> tuple[Block, ...]:
    """Vuelve a preguntar el alias: la ayuda explica la regla, los errores dicen por qué."""
    prompt = line("login.handle_prompt", locale)
    if problem == "help":
        return (line("login.help_1", locale), line("login.help_2", locale), prompt)
    key = "login.handle_reserved" if problem == "reserved" else "login.handle_invalid"
    return (line(key, locale, Role.DANGER), prompt)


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


HELP_SETTING_NAMES = (
    "green",
    "amber",
    "en",
    "es",
    "es_more",
    "ascii",
    "ascii_more",
    "utf8",
    "restart",
)
HELP_SETTING_KEYS = tuple(f"help.{name}" for name in HELP_SETTING_NAMES)


def help_screen(locale: Locale) -> tuple[Block, ...]:
    settings = tuple(line(key, locale) for key in HELP_SETTING_KEYS)
    return (
        line("help.text", locale),
        line("help.combat", locale),
        line("help.puzzle", locale),
        line("help.settings_title", locale, Role.SYSTEM),
        *settings,
    )

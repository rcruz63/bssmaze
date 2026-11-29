"""Pantallas BBS como modelos de vista: banner, boletines y menú (R8.1)."""

from telnet_tales.render.i18n import Locale, translate
from telnet_tales.render.pipeline import Block, Box, Text
from telnet_tales.render.theme import Role
from telnet_tales.server.reply import line

BULLETIN_COUNT = 8
BULLETINS_SHOWN = 2
BULLETIN_STEP = 3  # Coprimo con 8: las dos del par nunca coinciden y todas rotan.
ART_KEYS = tuple(f"login.art.{number}" for number in range(1, 6))
TAGLINE_KEYS = tuple(f"login.tagline.{number}" for number in range(1, 4))


def login_screen(locale: Locale) -> tuple[Block, ...]:
    art = "\n".join(translate(key, locale) for key in ART_KEYS)
    tagline = "\n".join(translate(key, locale) for key in TAGLINE_KEYS)
    return (Box(role=Role.TITLE, text=art), Text(role=Role.SYSTEM, text=tagline))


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


def bulletin_keys(seed: int) -> tuple[str, ...]:
    """Dos boletines que rotan con la semilla; la misma semilla da siempre los mismos."""
    first = seed % BULLETIN_COUNT
    numbers = (1 + (first + BULLETIN_STEP * n) % BULLETIN_COUNT for n in range(BULLETINS_SHOWN))
    return tuple(f"bulletin.{number}" for number in numbers)


def bulletins(locale: Locale, seed: int) -> Block:
    text = "\n".join(translate(key, locale) for key in bulletin_keys(seed))
    return Box(role=Role.SYSTEM, text=text, title=translate("bulletin.title", locale))


def menu(locale: Locale) -> tuple[Block, ...]:
    return (
        line("menu.title", locale, Role.TITLE),
        line("menu.play", locale),
        line("menu.quit", locale),
        line("menu.prompt", locale, Role.SYSTEM),
    )


def welcome(locale: Locale, seed: int) -> tuple[Block, ...]:
    return (bulletins(locale, seed), *menu(locale))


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
        line("help.map", locale),
        line("help.settings_title", locale, Role.SYSTEM),
        *settings,
    )

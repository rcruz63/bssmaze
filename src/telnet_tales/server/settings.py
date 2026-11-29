"""Órdenes `/` de preferencia: tema, idioma y juego de caracteres (steering retro-terminal)."""

from telnet_tales.render.boxes import Charset
from telnet_tales.server.token import TokenPayload

# Cada orden cambia un solo campo del token; el motor no se entera (son ajustes de pantalla).
SETTINGS: dict[str, dict[str, object]] = {
    "/green": {"theme": "green"},
    "/amber": {"theme": "amber"},
    "/en": {"locale": "en"},
    "/es": {"locale": "es-ES"},
    "/ascii": {"charset": Charset.ASCII},
    "/utf8": {"charset": Charset.UTF8},
}


def apply_setting(payload: TokenPayload, text: str) -> TokenPayload | None:
    """Devuelve el token con el ajuste aplicado, o None si el texto no es un ajuste."""
    change = SETTINGS.get(text.strip().lower())
    return None if change is None else payload.model_copy(update=change)

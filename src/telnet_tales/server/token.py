"""Token de sesión firmado con HMAC-SHA256 y caducidad (R13.4, R7.9).

El estado del juego nunca va en el token: vive en el `SaveStore`. El token solo lleva la
fase de la llamada y sus contadores, así la función Lambda no guarda nada entre peticiones.
"""

import base64
import binascii
import hashlib
import hmac
from typing import Literal

from pydantic import ValidationError

from telnet_tales.engine.models import FrozenModel
from telnet_tales.render.boxes import Charset
from telnet_tales.render.i18n import Locale
from telnet_tales.render.theme import ThemeName

TOKEN_LIFETIME_SECONDS = 1800  # 30 minutos: acota el tiempo ocioso de una sesión (R7.3).
Phase = Literal["handle", "menu", "playing"]


class TokenPayload(FrozenModel):
    handle: str | None = None
    phase: Phase = "handle"
    turns_used: int = 0
    llm_calls: int = 0
    exp: float
    theme: ThemeName = "green"
    locale: Locale = "en"
    charset: Charset = Charset.UTF8


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _mac(secret: str, body: str) -> str:
    return _b64(hmac.new(secret.encode(), body.encode("ascii"), hashlib.sha256).digest())


def sign_token(secret: str, payload: TokenPayload) -> str:
    body = _b64(payload.model_dump_json().encode())
    return f"{body}.{_mac(secret, body)}"


def verify_token(secret: str, token: str, now: float) -> TokenPayload | None:
    """Devuelve la carga solo si la firma es exacta y no ha caducado; nunca lanza (P16)."""
    body, _, mac = token.partition(".")
    if not body.isascii() or not hmac.compare_digest(mac.encode(), _mac(secret, body).encode()):
        return None
    try:
        payload = TokenPayload.model_validate_json(_unb64(body))
    except (ValidationError, binascii.Error, ValueError):
        return None
    return payload if payload.exp > now else None

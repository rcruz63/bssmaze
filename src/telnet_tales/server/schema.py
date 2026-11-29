"""Cuerpos de petición y respuesta de la fachada: estrictos y acotados (R7.8)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_TEXT = 200  # Mismo tope que el parser: el texto del jugador es dato acotado (R5.4).
MAX_USER = 64
MAX_PASSWORD = 128
MAX_TOKEN = 1024  # Un token firmado real mide unos cientos de bytes; más es basura.

ErrorCode = Literal["bad_login", "locked", "bad_token", "bad_request"]


class CommandRequest(BaseModel):
    # `extra="forbid"`: un campo desconocido es una petición mal formada, no se ignora.
    model_config = ConfigDict(extra="forbid", frozen=True)

    action: Literal["login", "command"]
    token: str | None = Field(default=None, max_length=MAX_TOKEN)
    user: str | None = Field(default=None, max_length=MAX_USER)
    password: str | None = Field(default=None, max_length=MAX_PASSWORD)
    text: str = Field(default="", max_length=MAX_TEXT)


class CommandResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    ok: bool
    output: str  # Texto ya formateado: 80 columnas, ANSI de 16 colores, CRLF.
    token: str | None = None
    baud: int = Field(default=0, ge=0)  # 0 = sin límite; el navegador pinta a baud/10 bytes/s.
    carrier_dropped: bool = False
    ending: bool = False
    error: ErrorCode | None = None

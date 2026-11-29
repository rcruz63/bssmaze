"""Construye la respuesta: pasa las vistas por la tubería de `render` y firma el token."""

from telnet_tales.render.i18n import Locale, translate
from telnet_tales.render.pipeline import Block, RenderOptions, Text, render
from telnet_tales.render.theme import Role
from telnet_tales.server.context import SessionContext
from telnet_tales.server.schema import CommandResponse, ErrorCode
from telnet_tales.server.token import TOKEN_LIFETIME_SECONDS, TokenPayload, sign_token

ANONYMOUS = TokenPayload(exp=0.0)  # Solo da preferencias de pantalla por defecto; nunca se firma.


def line(key: str, locale: Locale, role: Role = Role.BODY, **params: object) -> Text:
    return Text(role=role, text=translate(key, locale, **params))


def hang_up(locale: Locale) -> tuple[Block, ...]:
    return (line("no_carrier", locale, Role.DANGER),)


def reply(
    ctx: SessionContext,
    payload: TokenPayload | None,
    blocks: tuple[Block, ...],
    error: ErrorCode | None = None,
    ending: bool = False,
) -> CommandResponse:
    """`payload=None` responde sin token: pantalla de login y errores nunca dan sesión."""
    shown = payload or ANONYMOUS
    options = RenderOptions(theme=shown.theme, charset=shown.charset)
    # ASCII es subconjunto de UTF-8; el CP437 llegará con los bytes del adaptador Telnet.
    output = render(blocks, options).decode("utf-8")
    token = None
    if payload is not None and error is None and not ending:
        fresh = payload.model_copy(update={"exp": ctx.now() + TOKEN_LIFETIME_SECONDS})
        token = sign_token(ctx.auth.secret, fresh)
    return CommandResponse(ok=error is None, output=output, token=token, ending=ending, error=error)

"""Credenciales, comparación en tiempo constante y bloqueo por IP (R13.1-R13.3, R13.7)."""

import hmac
from collections.abc import Mapping
from typing import Literal

from telnet_tales.engine.models import FrozenModel
from telnet_tales.server.login_attempts import LoginAttempts

MIN_SECRET_LENGTH = 16  # Un secreto corto se adivina; mejor negarse a arrancar.
LoginResult = Literal["ok", "bad_login", "locked"]


class AuthConfigError(Exception):
    """Falta una credencial o el secreto es débil: el servidor no debe abrir sin login."""


class AuthConfig(FrozenModel):
    user: str
    password: str
    secret: str

    @classmethod
    def from_env(cls, environ: Mapping[str, str]) -> "AuthConfig":
        values = {
            "user": environ.get("WEB_USER", ""),
            "password": environ.get("WEB_PASSWORD", ""),
            "secret": environ.get("AUTH_SECRET", ""),
        }
        missing = [name for name, value in values.items() if not value]
        if missing or len(values["secret"]) < MIN_SECRET_LENGTH:
            # Solo se nombran los campos, nunca sus valores (R13.7).
            raise AuthConfigError(f"set WEB_USER, WEB_PASSWORD and AUTH_SECRET ({missing})")
        return cls(**values)


def _same(given: str | None, expected: str) -> bool:
    return hmac.compare_digest((given or "").encode(), expected.encode())


def credentials_match(config: AuthConfig, user: str | None, password: str | None) -> bool:
    # `&` y no `and`: se comparan siempre ambos campos, así el tiempo no delata cuál falló.
    return _same(user, config.user) & _same(password, config.password)


def authenticate(
    attempts: LoginAttempts,
    config: AuthConfig,
    client_id: str,
    request: tuple[str | None, str | None],
    now: float,
) -> LoginResult:
    """Un IP bloqueado ni siquiera prueba la contraseña; un acierto borra sus fallos."""
    if attempts.blocked_until(client_id, now) is not None:
        return "locked"
    if credentials_match(config, *request):
        attempts.reset(client_id)
        return "ok"
    attempts.register_failure(client_id, now)
    return "bad_login"

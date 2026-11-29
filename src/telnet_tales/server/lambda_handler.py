"""Manejador de AWS Lambda (HTTP API v2): solo mueve JSON alrededor de la fachada (ADR 0008).

Una sola ruta, `POST /api/command`. Todo lo que decide el juego está en `handle_command`.
Fallar cerrado: sin `AUTH_SECRET`, `WEB_USER` o `WEB_PASSWORD` nunca se sirve una partida.
Ni las respuestas ni los logs llevan trazas, secretos ni texto del jugador (R7.4, R13.7).
"""

import asyncio
import base64
import binascii
import json
import logging
import os
from dataclasses import replace
from typing import Any

from pydantic import ValidationError

from telnet_tales.server.auth import AuthConfigError
from telnet_tales.server.lambda_runtime import Runtime, build_runtime
from telnet_tales.server.schema import CommandRequest, CommandResponse
from telnet_tales.server.session import handle_command

LOG = logging.getLogger(__name__)
ROUTE = "/api/command"
MAX_BODY_BYTES = 2048  # Una orden válida mide unos 300 bytes; más es basura o un ataque.
UNKNOWN_IP = "unknown"
HEADERS = {"content-type": "application/json; charset=utf-8", "cache-control": "no-store"}
STATUS_BY_ERROR = {"bad_login": 401, "bad_token": 401, "locked": 429, "bad_request": 400}
_runtime: Runtime | None = None  # Caché de arranque en caliente: solo configuración.

Event = dict[str, Any]


def json_reply(status: int, body: str, extra: dict[str, str] | None = None) -> Event:
    return {"statusCode": status, "headers": {**HEADERS, **(extra or {})}, "body": body}


def failure(status: int, code: str) -> Event:
    return json_reply(status, json.dumps({"ok": False, "error": code}))


def read_body(event: Event) -> str | None:
    """El cuerpo como texto, o None si es demasiado grande o no se puede decodificar."""
    raw = event.get("body") or ""
    if len(raw) > MAX_BODY_BYTES * 2:  # Margen para el 4/3 de base64; el tope exacto va abajo.
        return None
    try:
        data = (
            base64.b64decode(raw, validate=True) if event.get("isBase64Encoded") else raw.encode()
        )
        return data.decode("utf-8") if len(data) <= MAX_BODY_BYTES else None
    except (binascii.Error, UnicodeError):
        return None


def parse_request(event: Event) -> CommandRequest | None:
    headers = {key.lower(): str(value) for key, value in (event.get("headers") or {}).items()}
    body = read_body(event)
    if body is None or not headers.get("content-type", "").lower().startswith("application/json"):
        return None
    try:
        return CommandRequest.model_validate_json(body)
    except ValidationError:
        return None  # Ni el motivo ni el texto recibido se devuelven ni se registran.


def client_ip(event: Event) -> str:
    http = (event.get("requestContext") or {}).get("http") or {}
    return str(http.get("sourceIp") or UNKNOWN_IP)


def route_error(event: Event) -> Event | None:
    http = (event.get("requestContext") or {}).get("http") or {}
    if event.get("rawPath") != ROUTE:
        return failure(404, "not_found")
    if http.get("method") != "POST":
        return json_reply(405, json.dumps({"ok": False, "error": "method"}), {"allow": "POST"})
    return None


def respond(response: CommandResponse) -> Event:
    status = STATUS_BY_ERROR.get(response.error or "", 200)
    return json_reply(status, response.model_dump_json())


def handle_event(event: Event, runtime: Runtime) -> Event:
    """Función pura sobre el evento: los tests la llaman con un `Runtime` inyectado."""
    refused = route_error(event)
    if refused is not None:
        return refused
    request = parse_request(event)
    if request is None:
        bad = CommandResponse(ok=False, output="", error="bad_request")
        return respond(bad)
    context = replace(runtime.context, client_id=client_ip(event))
    return respond(asyncio.run(handle_command(runtime.store, request, context)))


def get_runtime() -> Runtime:
    global _runtime  # noqa: PLW0603 - caché de módulo a propósito: arranque en caliente
    if _runtime is None:
        _runtime = build_runtime(os.environ)
    return _runtime


def handler(event: Event, context: object) -> Event:
    try:
        return handle_event(event, get_runtime())
    except AuthConfigError as error:
        LOG.error("server refuses to serve: %s", error)  # Solo nombra campos, nunca valores.
        return failure(503, "unavailable")
    except Exception as error:  # noqa: BLE001 - frontera: el cliente nunca ve una traza
        LOG.error("unhandled %s", type(error).__name__)
        return failure(500, "internal")

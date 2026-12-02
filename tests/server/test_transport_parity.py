"""Paridad de transportes: misma semilla y guion por Telnet (modo bruto) y por el manejador Lambda
dan los mismos bytes UTF-8 (R7.6, P14). Hay también un archivo dorado.

Regenerar tras un cambio intencionado: `uv run python -m tests.server.golden_make`.
"""

import asyncio
import json
from pathlib import Path

from telnet_tales.render.i18n import translate
from telnet_tales.server.context import SessionContext, load_default_story
from telnet_tales.server.lambda_handler import handle_event
from telnet_tales.server.lambda_runtime import Runtime
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.telnet import LOOPBACK, TelnetService
from tests.server.session_driver import AUTH
from tests.server.test_telnet import no_sleep, running_raw

GOLDEN = Path(__file__).parent / "golden" / "transport_parity.ans"
SCRIPT = ["ana", "1", "look", "go north", "take lantern", "inventory", "help", "go west", "quit"]
USER_PROMPT = translate("login.user_prompt") + " "
PASSWORD_PROMPT = translate("login.password_prompt") + " "
PLAY_PROMPT = "> "
BANNER = b"CONNECT\r\n"  # Banner de transporte del Telnet local (baud 0 en la prueba).
RAW_NOTE = f"[{translate('login.raw_note')}]\r\n"


def make_context() -> SessionContext:
    # Sin caída de portadora y con semilla fija: el guion no entra en combate.
    return SessionContext(
        story=load_default_story(), auth=AUTH, new_seed=lambda: 7, drop_chance=None
    )


def post(runtime: Runtime, body: dict[str, str | None]) -> dict[str, object]:
    event = {
        "rawPath": "/api/command",
        "headers": {"content-type": "application/json"},
        "requestContext": {"http": {"method": "POST", "sourceIp": "10.0.0.1"}},
        "body": json.dumps(body),
    }
    answer: dict[str, object] = json.loads(handle_event(event, runtime)["body"])
    return answer


def lambda_stream() -> bytes:
    """Lo que vería el navegador: salida del servidor más los avisos que pinta el cliente."""
    runtime = Runtime(MemoryStore(), make_context())
    screen = str(post(runtime, {"action": "login"})["output"]) + USER_PROMPT + PASSWORD_PROMPT
    login = post(runtime, {"action": "login", "user": AUTH.user, "password": AUTH.password})
    parts, token = [screen, str(login["output"])], str(login["token"])
    for text in SCRIPT:
        reply = post(runtime, {"action": "command", "token": token, "text": text})
        parts += [PLAY_PROMPT, str(reply["output"])]
        token = str(reply["token"])
    return "".join(parts).encode("utf-8")


async def telnet_stream() -> bytes:
    service = TelnetService(MemoryStore(), make_context(), 0)
    service.raw, service.sleep = True, no_sleep
    async with running_raw(service) as port:
        reader, writer = await asyncio.open_connection(LOOPBACK, port)
        lines = [AUTH.user, AUTH.password, *SCRIPT]
        writer.write("".join(f"{line}\r\n" for line in lines).encode())
        received = await asyncio.wait_for(reader.read(), 10)  # Hasta que el servidor cuelga.
        writer.close()
    # El banner `CONNECT` y el aviso raw son de transporte: la paridad se compara después.
    assert received.startswith(BANNER + RAW_NOTE.encode())
    return received[len(BANNER) + len(RAW_NOTE) :]


def telnet_bytes() -> bytes:
    return asyncio.run(telnet_stream())


def test_p14_telnet_and_lambda_send_the_same_bytes() -> None:
    web, telnet = lambda_stream(), telnet_bytes()
    # La última petición de la llamada es `quit`: el cliente web no vuelve a pintar el aviso.
    assert web.removesuffix(PLAY_PROMPT.encode()) == telnet.removesuffix(PLAY_PROMPT.encode())
    assert b"NO CARRIER" in web and b"\xff" not in web


def test_transport_parity_matches_the_golden_file() -> None:
    assert lambda_stream() == GOLDEN.read_bytes()

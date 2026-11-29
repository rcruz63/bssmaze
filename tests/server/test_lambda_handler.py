"""Manejador Lambda: ruta, límites, fallar cerrado y flujo completo sin red (R7, R13)."""

import base64
import json
import logging
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.server import lambda_handler
from telnet_tales.server.lambda_handler import MAX_BODY_BYTES, handle_event, handler
from telnet_tales.server.lambda_runtime import Runtime, build_runtime
from telnet_tales.server.memory_store import MemoryStore

ENV = {"WEB_USER": "sysop", "WEB_PASSWORD": "hunter22", "AUTH_SECRET": "k" * 32}
JSON_HEADERS = {"content-type": "application/json"}
Event = dict[str, Any]


def make_event(
    body: object = None,
    method: str = "POST",
    ip: str = "1.2.3.4",
    headers: dict[str, str] | None = None,
    base64_body: bool = False,
) -> Event:
    return {
        "rawPath": "/api/command",
        "headers": JSON_HEADERS if headers is None else headers,
        "requestContext": {"http": {"method": method, "sourceIp": ip}},
        "body": body if isinstance(body, str) or body is None else json.dumps(body),
        "isBase64Encoded": base64_body,
    }


@pytest.fixture
def runtime() -> Runtime:
    return build_runtime(ENV, MemoryStore())


def call(event: Event, runtime: Runtime) -> tuple[int, dict[str, Any]]:
    result = handle_event(event, runtime)
    return result["statusCode"], json.loads(result["body"])


def login(runtime: Runtime, ip: str = "1.2.3.4", password: str = "hunter22") -> tuple[int, Any]:
    body = {"action": "login", "user": "sysop", "password": password}
    return call(make_event(body, ip=ip), runtime)


def test_login_screen_needs_no_credentials(runtime: Runtime) -> None:
    status, body = call(make_event({"action": "login"}, ip="9.9.9.9"), runtime)
    assert status == 200 and "THE TELNET TALES BBS" in body["output"] and body["token"] is None


def test_full_login_and_command_round_trip(runtime: Runtime) -> None:
    status, body = login(runtime)
    assert status == 200 and body["token"] and "handle" in body["output"]
    request = {"action": "command", "token": body["token"], "text": "ana"}
    status, menu = call(make_event(request), runtime)
    assert status == 200 and "SysOp bulletins" in menu["output"] and menu["token"]


def test_wrong_method_and_path(runtime: Runtime) -> None:
    assert call(make_event({}, method="GET"), runtime)[0] == 405
    assert handle_event(make_event({}, method="GET"), runtime)["headers"]["allow"] == "POST"
    assert call({**make_event({}), "rawPath": "/api/other"}, runtime)[0] == 404


@pytest.mark.parametrize(
    "event",
    [
        make_event("{not json"),
        make_event({"action": "dance"}),
        make_event({"action": "login", "extra": 1}),
        make_event({"action": "command", "text": "x" * 201}),
        make_event({"action": "login"}, headers={"content-type": "text/plain"}),
        make_event({"action": "login"}, headers={}),
        make_event("x" * (MAX_BODY_BYTES + 1)),
        make_event("###", base64_body=True),
        make_event(None),
    ],
)
def test_malformed_requests_get_a_generic_400(event: Event, runtime: Runtime) -> None:
    status, body = call(event, runtime)
    assert status == 400 and body["error"] == "bad_request" and body["token"] is None


def test_base64_body_is_accepted(runtime: Runtime) -> None:
    raw = base64.b64encode(json.dumps({"action": "login"}).encode()).decode()
    status, body = call(make_event(raw, base64_body=True), runtime)
    assert status == 200 and "BBS" in body["output"]


def test_lockout_is_per_source_ip(runtime: Runtime) -> None:
    statuses = [login(runtime, ip="6.6.6.6", password="bad")[0] for _ in range(3)]
    assert statuses[0] == 401 and statuses[-1] == 429
    assert login(runtime, ip="7.7.7.7")[0] == 200  # Otra IP no se ve afectada.


@pytest.mark.parametrize("missing", ["AUTH_SECRET", "WEB_PASSWORD", "WEB_USER"])
def test_missing_credentials_fail_closed_without_leaking(
    missing: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv(missing)
    monkeypatch.setattr(lambda_handler, "_runtime", None)
    result = handler(make_event({"action": "login"}), None)
    assert result["statusCode"] == 503
    assert json.loads(result["body"]) == {"ok": False, "error": "unavailable"}
    assert "hunter22" not in result["body"] and "k" * 32 not in result["body"]


def test_internal_errors_hide_traces_and_secrets(
    runtime: Runtime, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def boom(*args: object) -> None:
        raise RuntimeError("secret hunter22 /home/x/file.py")

    monkeypatch.setattr(lambda_handler, "_runtime", runtime)
    monkeypatch.setattr(lambda_handler, "handle_command", boom)
    with caplog.at_level(logging.DEBUG):
        result = handler(make_event({"action": "login"}), None)
    assert result["statusCode"] == 500 and "hunter22" not in result["body"]
    assert "Traceback" not in result["body"] and "hunter22" not in caplog.text


def test_runtime_is_cached_between_warm_invocations(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("STATE_TABLE_NAME", "")
    monkeypatch.setattr(lambda_handler, "_runtime", None)
    assert lambda_handler.get_runtime() is lambda_handler.get_runtime()


def test_default_provider_is_offline(runtime: Runtime) -> None:
    assert runtime.context.llm is None  # Sin LLM_PROVIDER no se gasta nada.
    assert build_runtime({**ENV, "LLM_PROVIDER": "offline"}, MemoryStore()).context.llm is None


@settings(max_examples=100, deadline=None)
@given(body=st.text(max_size=300), headers=st.sampled_from([{}, JSON_HEADERS]))
def test_any_body_gets_a_json_answer_never_an_exception(body: str, headers: dict[str, str]) -> None:
    result = handle_event(make_event(body, headers=headers), build_runtime(ENV, MemoryStore()))
    assert result["statusCode"] in (200, 400) and isinstance(json.loads(result["body"]), dict)

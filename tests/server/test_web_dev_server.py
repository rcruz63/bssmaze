"""Servidor web local: estáticos seguros y /api/command por loopback (14.4)."""

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

import serve_web
from telnet_tales.server.lambda_runtime import build_runtime
from telnet_tales.server.memory_store import MemoryStore

ENV = {"WEB_USER": "guest", "WEB_PASSWORD": "guest", "AUTH_SECRET": "k" * 32}


@pytest.fixture
def base_url(tmp_path: Path) -> Iterator[str]:
    (tmp_path / "index.html").write_text("<p>hi</p>", encoding="utf-8")
    (tmp_path / "app.js").write_text("export {}", encoding="utf-8")
    (tmp_path.parent / "secret.txt").write_text("nope", encoding="utf-8")
    server = serve_web.make_server(build_runtime(ENV, MemoryStore()), 0, tmp_path)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def fetch(url: str, body: dict[str, str] | None = None) -> tuple[int, str, str]:
    data = None if body is None else json.dumps(body).encode()
    headers = {"content-type": "application/json"}
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=5) as reply:
            return reply.status, reply.headers["content-type"], reply.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, "", error.read().decode()


def test_serves_index_and_javascript_with_the_right_type(base_url: str) -> None:
    assert fetch(base_url + "/")[0] == 200
    status, kind, _ = fetch(base_url + "/app.js")
    assert status == 200 and kind.startswith("text/javascript")


@pytest.mark.parametrize("path", ["/../secret.txt", "/%2e%2e/secret.txt", "/nope.js"])
def test_never_serves_files_outside_static(base_url: str, path: str) -> None:
    assert fetch(base_url + path)[0] == 404


def test_post_reaches_the_lambda_handler(base_url: str) -> None:
    status, kind, body = fetch(base_url + "/api/command", {"action": "login"})
    assert status == 200 and "json" in kind and "THE TELNET TALES BBS" in json.loads(body)["output"]


def test_server_binds_loopback_only() -> None:
    server = serve_web.make_server(build_runtime(ENV, MemoryStore()), 0)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


def test_make_web_uses_the_env_factory_and_defaults_to_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert serve_web.local_runtime(tmp_path).context.llm is None
    monkeypatch.setenv("LLM_PROVIDER", "bedrock")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "fake-model")
    assert serve_web.local_runtime(tmp_path).context.llm is not None

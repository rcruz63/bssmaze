"""Servidor local para probar la terminal CRT (tarea 14.4). NO es el producto desplegado.

Sirve `static/` y enruta `POST /api/command` al mismo manejador Lambda, en el mismo proceso,
con guardados en archivos y el narrador offline. Solo escucha en 127.0.0.1.
Uso: `make web` y abre http://127.0.0.1:8080 (usuario y clave por defecto: guest / guest).
"""

import argparse
import mimetypes
import os
import secrets
import sys
import tempfile
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer

from telnet_tales.server.file_store import FileStore
from telnet_tales.server.lambda_handler import MAX_BODY_BYTES, handle_event
from telnet_tales.server.lambda_runtime import Runtime, build_runtime

LOOPBACK = "127.0.0.1"  # Fijo: nunca 0.0.0.0, es una herramienta de desarrollo.
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
DEV_DEFAULTS = {"WEB_USER": "guest", "WEB_PASSWORD": "guest"}
mimetypes.add_type("text/javascript", ".js")


def local_runtime(saves: Path) -> Runtime:
    env = {**DEV_DEFAULTS, "AUTH_SECRET": secrets.token_hex(16), **os.environ}
    return build_runtime(
        {**env, "LLM_PROVIDER": env.get("LLM_PROVIDER", "offline")}, FileStore(saves)
    )


def resolve_static(root: Path, url_path: str) -> Path | None:
    """Ruta dentro de `root` o None: `..` y enlaces fuera de la carpeta nunca se sirven."""
    relative = url_path.split("?", maxsplit=1)[0].lstrip("/") or "index.html"
    candidate = (root / relative).resolve()
    return candidate if candidate.is_file() and root.resolve() in candidate.parents else None


def make_handler(runtime: Runtime, root: Path) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return None  # Ni texto del jugador ni rutas en el log (R7.4).

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("content-type", content_type)
            self.send_header("content-length", str(len(body)))
            self.send_header("cache-control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            path = resolve_static(root, self.path)
            if path is None:
                return self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")
            kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            return self._send(HTTPStatus.OK, path.read_bytes(), kind)

        def do_POST(self) -> None:  # noqa: N802
            size = min(int(self.headers.get("content-length") or 0), MAX_BODY_BYTES + 1)
            event = {
                "rawPath": self.path.split("?")[0],
                "headers": {key.lower(): value for key, value in self.headers.items()},
                "requestContext": {"http": {"method": "POST", "sourceIp": self.client_address[0]}},
                "body": self.rfile.read(size).decode("utf-8", errors="replace"),
            }
            result = handle_event(event, runtime)
            self._send(
                result["statusCode"], result["body"].encode(), result["headers"]["content-type"]
            )

    return Handler


class LocalServer(ThreadingHTTPServer):
    def server_bind(self) -> None:
        # `HTTPServer.server_bind` resuelve el nombre del equipo (`getfqdn`) y tarda decenas de
        # segundos sin DNS; en loopback no hace falta.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = LOOPBACK, self.server_address[1]


def make_server(runtime: Runtime, port: int, root: Path = STATIC_DIR) -> ThreadingHTTPServer:
    return LocalServer((LOOPBACK, port), make_handler(runtime, root))


def main() -> None:
    parser = argparse.ArgumentParser(description="Local web terminal for The Telnet Tales.")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--saves", type=Path, default=Path(tempfile.gettempdir()) / "telnet_tales")
    args = parser.parse_args()
    server = make_server(local_runtime(args.saves), args.port)
    sys.stderr.write(f"[dev] web terminal on http://{LOOPBACK}:{args.port} (guest / guest)\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("[dev] web server stopped\n")


if __name__ == "__main__":
    main()

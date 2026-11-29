.PHONY: telnet telnet-raw check test lint format typecheck scripts smoke-deploy package web

check: lint typecheck test scripts

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .

typecheck:
	uv run mypy

test:
	uv run pytest

scripts:
	uv run python scripts/check_file_length.py
	uv run python scripts/check_nested_loops.py src scripts
	uv run python scripts/check_gitignore_kiro.py
	uv run python scripts/validate_story_graph.py

# Servidor Telnet local (tarea 8): solo 127.0.0.1; BAUD=0 desactiva el ritmo.
telnet:
	uv run python -m telnet_tales.server.telnet --port $(or $(PORT),2323) --baud $(or $(BAUD),2400)

# Para `nc`: sin negociación Telnet (nada de rombos), pero el terminal muestra la clave.
telnet-raw:
	uv run python -m telnet_tales.server.telnet --raw --port $(or $(PORT),2323) --baud $(or $(BAUD),2400)

# Despliegue de humo (tarea S1). La subida de index.html es manual, ver docs/despliegue-aws.md.
smoke-deploy:
	cd infra && sam build && sam deploy --no-confirm-changeset

# Zip de la Lambda (tarea 14.3): dist/telnet-tales.zip, arm64, sin boto3.
package:
	uv run python scripts/build_package.py

# Terminal CRT local (tarea 14.4): http://127.0.0.1:8080, login guest / guest, narrador offline.
web:
	uv run python scripts/serve_web.py --port $(or $(PORT),8080)

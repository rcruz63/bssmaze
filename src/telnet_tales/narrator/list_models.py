"""Lista los modelos disponibles (R4.9): `uv run python -m telnet_tales.narrator.list_models`.

Solo llamadas de lectura. Bedrock usa las credenciales del entorno (`AWS_PROFILE`, rol);
Gemini solo se consulta si existe `GEMINI_API_KEY`. Nunca imprime claves.
"""

import os
import sys
from collections.abc import Iterable, Mapping


def bedrock_lines(region: str) -> list[str]:
    import boto3  # noqa: PLC0415 - perezoso: solo esta herramienta lo necesita

    client = boto3.client("bedrock", region_name=region)
    models = client.list_foundation_models(byOutputModality="TEXT")["modelSummaries"]
    profiles = client.list_inference_profiles()["inferenceProfileSummaries"]
    return [
        *(f"bedrock model    {item['modelId']}" for item in models),
        *(f"bedrock profile  {item['inferenceProfileId']}" for item in profiles),
    ]


def gemini_lines(api_key: str) -> list[str]:
    from google import genai  # noqa: PLC0415

    client = genai.Client(api_key=api_key)
    return [f"gemini model     {model.name}" for model in client.models.list()]


def collect(env: Mapping[str, str]) -> Iterable[str]:
    region = env.get("AWS_REGION", "us-east-1")
    try:
        yield from bedrock_lines(region)
    except Exception as error:  # noqa: BLE001 - herramienta de diagnóstico: informa y sigue
        yield f"bedrock: unavailable ({type(error).__name__})"
    key = env.get("GEMINI_API_KEY", "")
    if not key:
        yield "gemini: skipped (no GEMINI_API_KEY)"
        return
    try:
        yield from gemini_lines(key)
    except Exception as error:  # noqa: BLE001
        yield f"gemini: unavailable ({type(error).__name__})"


def main() -> int:
    for text in collect(os.environ):
        sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

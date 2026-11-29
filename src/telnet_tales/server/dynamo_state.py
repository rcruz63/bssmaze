"""`DynamoStateStore`: una sola tabla para guardados, tope diario y bloqueos (ADR 0009, 0010).

Claves (sin sort key, sin `Scan` ni `Query`: solo acceso por clave exacta):
`SAVE#<alias>`, `BUDGET#<YYYY-MM-DD>` y `AUTH#<ip>`. `boto3` se importa tarde: ya viene en el
runtime de Lambda y las pruebas usan un cliente falso.
"""

import time
from collections.abc import Callable
from typing import Any, Protocol

from pydantic import ValidationError

from telnet_tales.server.login_attempts import lockout_seconds
from telnet_tales.server.saves import SaveGame, require_valid_handle

SAVE_TTL_SECONDS = 30 * 86400  # Un guardado abandonado caduca a los 30 días.
BUDGET_TTL_SECONDS = 2 * 86400  # El contador de un día ya no sirve pasado el día siguiente.
AUTH_TTL_SECONDS = 3600  # Más que el bloqueo máximo (15 min): el registro se limpia solo.
MAX_IP_CHARS = 64  # Una IPv6 mide 45; el tope evita claves desmesuradas con un valor raro.
CONDITION_FAILED = "ConditionalCheckFailedException"
# `ttl` es palabra reservada de DynamoDB: todos los nombres de atributo van con alias.
NAMES = {"#t": "ttl", "#c": "calls", "#f": "failures", "#b": "blocked_until"}
BUDGET_UPDATE = "ADD #c :one SET #t = :ttl"
BUDGET_CONDITION = "attribute_not_exists(#c) OR #c < :cap"
FAILURE_UPDATE = "ADD #f :one SET #t = :ttl"
BLOCK_UPDATE = "SET #b = :until, #t = :ttl"
BLOCK_CONDITION = "attribute_not_exists(#b) OR #b < :until"


class DynamoClient(Protocol):
    """Parte del cliente `dynamodb` (API de bajo nivel) que usamos; los tests aportan uno falso."""

    def get_item(self, **kwargs: Any) -> dict[str, Any]: ...  # noqa: ANN401

    def put_item(self, **kwargs: Any) -> dict[str, Any]: ...  # noqa: ANN401

    def update_item(self, **kwargs: Any) -> dict[str, Any]: ...  # noqa: ANN401

    def delete_item(self, **kwargs: Any) -> dict[str, Any]: ...  # noqa: ANN401


def make_client(region: str | None = None) -> DynamoClient:
    import boto3  # noqa: PLC0415 - perezoso a propósito: no hace falta en el zip ni en tests

    client: DynamoClient = boto3.client("dynamodb", region_name=region)
    return client


def error_code(error: Exception) -> str:
    response = getattr(error, "response", None)
    code = response.get("Error", {}).get("Code", "") if isinstance(response, dict) else ""
    return str(code)


def number(value: float) -> dict[str, str]:
    return {"N": repr(float(value)) if value % 1 else str(int(value))}


class DynamoStateStore:
    """Cumple `StateStore`. Cada método es una o dos llamadas a la API por clave exacta."""

    def __init__(
        self,
        table_name: str,
        client: DynamoClient | None = None,
        now: Callable[[], float] = time.time,
    ) -> None:
        super().__init__()
        self._table = table_name
        self._client_or_none = client
        self._now = now

    @property
    def _client(self) -> DynamoClient:
        if self._client_or_none is None:
            self._client_or_none = make_client()
        return self._client_or_none

    def _key(self, pk: str) -> dict[str, Any]:
        return {"pk": {"S": pk}}

    def _ttl(self, seconds: int) -> dict[str, str]:
        return number(int(self._now()) + seconds)

    # --- SaveStore ---
    def load(self, player_id: str) -> SaveGame | None:
        key = self._key(f"SAVE#{require_valid_handle(player_id)}")
        item = self._client.get_item(TableName=self._table, Key=key, ConsistentRead=True)
        raw = item.get("Item", {}).get("save", {}).get("S")
        if raw is None:
            return None
        try:
            return SaveGame.model_validate_json(raw)
        except ValidationError:
            # Un guardado roto se descarta y la partida empieza de nuevo (R10.2).
            self.delete(player_id)
            return None

    def save(self, player_id: str, save_game: SaveGame) -> None:
        pk = f"SAVE#{require_valid_handle(player_id)}"
        item = {**self._key(pk), "save": {"S": save_game.model_dump_json()}}
        item["ttl"] = self._ttl(SAVE_TTL_SECONDS)
        self._client.put_item(TableName=self._table, Item=item)

    def delete(self, player_id: str) -> None:
        key = self._key(f"SAVE#{require_valid_handle(player_id)}")
        self._client.delete_item(TableName=self._table, Key=key)

    # --- DailyBudget ---
    def try_consume(self, day: str, cap: int) -> bool:
        if cap <= 0:
            # La condición deja pasar el primer uso (el atributo no existe): con tope 0 no hay uso.
            return False
        values = {":one": {"N": "1"}, ":cap": number(cap), ":ttl": self._ttl(BUDGET_TTL_SECONDS)}
        return self._guarded_update(f"BUDGET#{day}", BUDGET_UPDATE, BUDGET_CONDITION, values)

    def _guarded_update(self, pk: str, update: str, condition: str, values: dict[str, Any]) -> bool:
        # La condición la evalúa DynamoDB de forma atómica: sin carreras entre Lambdas (P15).
        try:
            self._client.update_item(
                TableName=self._table,
                Key=self._key(pk),
                UpdateExpression=update,
                ConditionExpression=condition,
                ExpressionAttributeNames=_names_in(update, condition),
                ExpressionAttributeValues=values,
            )
        except Exception as error:
            if error_code(error) == CONDITION_FAILED:
                return False
            raise
        return True

    # --- LoginAttempts ---
    def _auth_key(self, ip: str) -> str:
        return f"AUTH#{ip[:MAX_IP_CHARS]}"

    def register_failure(self, ip: str, now: float) -> None:
        pk = self._auth_key(ip)
        ttl = self._ttl(AUTH_TTL_SECONDS)
        response = self._client.update_item(
            TableName=self._table,
            Key=self._key(pk),
            UpdateExpression=FAILURE_UPDATE,
            ExpressionAttributeNames=_names_in(FAILURE_UPDATE),
            ExpressionAttributeValues={":one": {"N": "1"}, ":ttl": ttl},
            ReturnValues="UPDATED_NEW",
        )
        failures = int(response["Attributes"]["failures"]["N"])
        until = number(now + lockout_seconds(failures))
        # La condición evita que un reloj que retrocede acorte un bloqueo ya impuesto (P16).
        self._guarded_update(pk, BLOCK_UPDATE, BLOCK_CONDITION, {":until": until, ":ttl": ttl})

    def blocked_until(self, ip: str, now: float) -> float | None:
        key = self._key(self._auth_key(ip))
        item = self._client.get_item(TableName=self._table, Key=key, ConsistentRead=True)
        raw = item.get("Item", {}).get("blocked_until", {}).get("N")
        until = None if raw is None else float(raw)
        return until if until is not None and until > now else None

    def reset(self, ip: str) -> None:
        self._client.delete_item(TableName=self._table, Key=self._key(self._auth_key(ip)))


def _names_in(*expressions: str) -> dict[str, str]:
    """Solo los alias que aparecen: DynamoDB rechaza alias sin usar."""
    text = " ".join(expressions)
    return {alias: name for alias, name in NAMES.items() if alias in text}

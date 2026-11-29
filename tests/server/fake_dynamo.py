"""Cliente DynamoDB falso en memoria para las pruebas (sin red, sin `boto3`).

Entiende solo las expresiones que usa `DynamoStateStore` (`SET`, `ADD` y la condición
`attribute_not_exists(x) OR x < :v`). Una expresión nueva falla con `AssertionError`: así un
cambio en la tienda obliga a revisar este falso. No tiene `scan` ni `query`: si la tienda los
llamara, la prueba rompería (sin recorridos de tabla).
"""

import re
from threading import Lock
from typing import Any

CONDITION = re.compile(r"attribute_not_exists\((#\w+)\) OR (#\w+) < (:\w+)")
CLAUSE = re.compile(r"(SET|ADD)\s+(.*?)(?=\s+(?:SET|ADD)\s|$)")
Item = dict[str, Any]


class FakeConditionError(Exception):
    """Imita el `ClientError` de botocore: solo se lee `.response["Error"]["Code"]`."""

    def __init__(self) -> None:
        super().__init__("conditional check failed")
        self.response = {"Error": {"Code": "ConditionalCheckFailedException"}}


class FakeDynamo:
    def __init__(self) -> None:
        self.items: dict[str, Item] = {}
        self.calls: list[str] = []
        self._lock = Lock()

    def get_item(self, **kwargs: Any) -> dict[str, Any]:  # noqa: ANN401
        self.calls.append("get_item")
        item = self.items.get(kwargs["Key"]["pk"]["S"])
        return {} if item is None else {"Item": dict(item)}

    def put_item(self, **kwargs: Any) -> dict[str, Any]:  # noqa: ANN401
        self.calls.append("put_item")
        self.items[kwargs["Item"]["pk"]["S"]] = dict(kwargs["Item"])
        return {}

    def delete_item(self, **kwargs: Any) -> dict[str, Any]:  # noqa: ANN401
        self.calls.append("delete_item")
        self.items.pop(kwargs["Key"]["pk"]["S"], None)
        return {}

    def update_item(self, **kwargs: Any) -> dict[str, Any]:  # noqa: ANN401
        self.calls.append("update_item")
        with self._lock:  # DynamoDB aplica condición y cambio como una sola operación.
            names, values = kwargs["ExpressionAttributeNames"], kwargs["ExpressionAttributeValues"]
            item = self.items.setdefault(kwargs["Key"]["pk"]["S"], dict(kwargs["Key"]))
            self._check(kwargs.get("ConditionExpression"), item, names, values)
            changed = self._apply(kwargs["UpdateExpression"], item, names, values)
        return {"Attributes": changed} if kwargs.get("ReturnValues") == "UPDATED_NEW" else {}

    def _check(
        self, condition: str | None, item: Item, names: dict[str, str], values: Item
    ) -> None:
        if condition is None:
            return
        match = CONDITION.fullmatch(condition)
        assert match, f"unsupported condition: {condition}"
        name = names[match.group(1)]
        if name in item and not float(item[name]["N"]) < float(values[match.group(3)]["N"]):
            self._drop_empty(item)
            raise FakeConditionError

    def _drop_empty(self, item: Item) -> None:
        # Un `UpdateItem` fallido no crea el ítem; aquí se creó antes de comprobar.
        if set(item) == {"pk"}:
            self.items.pop(item["pk"]["S"], None)

    def _apply(self, update: str, item: Item, names: dict[str, str], values: Item) -> Item:
        changed: Item = {}
        for action, body in CLAUSE.findall(update):
            if action == "ADD":
                alias, token = body.split()
                name = names[alias]
                total = float(item.get(name, {"N": "0"})["N"]) + float(values[token]["N"])
                changed[name] = item[name] = {"N": str(int(total))}
            else:
                changed.update(self._set(body, item, names, values))
        return changed

    def _set(self, body: str, item: Item, names: dict[str, str], values: Item) -> Item:
        pairs = [part.split(" = ") for part in body.split(", ")]
        assigned = {names[alias.strip()]: values[token.strip()] for alias, token in pairs}
        item.update(assigned)
        return assigned

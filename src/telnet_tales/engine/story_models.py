"""Datos de historia que el motor necesita para validar acciones (R2.1)."""

from typing import Literal, Self

from pydantic import Field, model_validator

from telnet_tales.engine.combat_tuning import DEFAULT_ENEMY_DEFENSE
from telnet_tales.engine.models import MAX_MODIFIER, FrozenModel

StatName = Literal["wits", "brawn", "luck"]


class Requirement(FrozenModel):
    # Los modelos viven en `engine` porque `rules` debe validar salidas sin importar `stories`
    # (la dependencia va de `stories` hacia `engine`, nunca al revés).
    item: str | None = None
    stat: StatName | None = None
    minimum: int = Field(default=1, ge=0, le=MAX_MODIFIER)

    @model_validator(mode="after")
    def _exactly_one_condition(self) -> Self:
        # Una condición doble sería ambigua para el jugador y para el narrador.
        if (self.item is None) == (self.stat is None):
            raise ValueError("requirement needs exactly one of item or stat")
        return self


class Exit(FrozenModel):
    label: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    requirement: Requirement | None = None
    # Una salida oculta no se lista hasta que el motor la revela (acertijo o `search`).
    hidden: bool = False


class Riddle(FrozenModel):
    # Todo el texto gracioso vive en la historia; el motor solo compara respuestas normalizadas.
    question: str = Field(min_length=1)
    answers: tuple[str, ...] = Field(min_length=1)
    reveals: str = Field(min_length=1)  # Etiqueta de la salida oculta que abre la respuesta.
    success_line: str = Field(min_length=1)
    wrong_reply_pool: tuple[str, ...] = Field(min_length=1)
    attempts: int = Field(default=3, ge=1)  # Fallos tras los cuales el acertijo regala una pista.


class SearchSpot(FrozenModel):
    reveals: str = Field(min_length=1)
    found_line: str = Field(min_length=1)
    nothing_line: str = Field(min_length=1)  # Respuesta cuando ya se encontró o no hay nada.


class Encounter(FrozenModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    hit_points: int = Field(ge=1)
    attack_bonus: int = Field(ge=0)
    damage: int = Field(ge=1)
    defense: int = Field(default=DEFAULT_ENEMY_DEFENSE, ge=1)  # Dificultad de acertarle.
    flavor_hint: str = ""


class MapSpot(FrozenModel):
    # Posición de la sala en la cuadrícula del mapa (x a la derecha, y hacia abajo) y su rótulo.
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    label: str = Field(min_length=1, max_length=10)


class StoryNode(FrozenModel):
    id: str = Field(min_length=1)
    title: str
    text: str
    exits: tuple[Exit, ...] = ()
    items: tuple[str, ...] = ()
    encounter: str | None = None
    is_ending: bool = False
    # Solo los finales distinguen victoria de derrota; así se comprueba que la historia es ganable.
    outcome: Literal["victory", "defeat"] | None = None
    riddle: Riddle | None = None
    search: SearchSpot | None = None
    map_spot: MapSpot | None = None  # Sin posición, la sala no sale en el mapa (p. ej. finales).
    hints: tuple[str, ...] = ()  # Pistas progresivas de la sala, de la más vaga a la más clara.


class Story(FrozenModel):
    start: str
    nodes: dict[str, StoryNode]
    encounters: dict[str, Encounter] = {}

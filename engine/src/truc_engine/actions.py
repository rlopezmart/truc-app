"""Accions que un jugador pot fer.

Ara mateix només se'n pot fer una: jugar una carta. La fita 1 no implementa el
sistema d'apostes (vegeu la capçalera de docs/game-rules.md).

`PlayCard` ja porta el camp discriminant `kind`, de manera que quan arribin
`CallTruc`, `Accept`, `Decline` i `RaiseBet` n'hi haurà prou d'afegir-les a la
unió: ni `GameState` ni les signatures de `legal_actions()` i `apply_action()`
no s'han de tocar.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from truc_engine.cards import Card


class PlayCard(BaseModel):
    """Jugar una carta de la mà a la bassa en curs."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["play_card"] = "play_card"
    card: Card

    def __str__(self) -> str:
        return f"juga {self.card}"


type Action = PlayCard
"""Unió de totes les accions.

De moment té un sol membre. Quan n'hi hagi més serà una unió discriminada per
`kind`: `PlayCard | CallTruc | Accept | Decline | RaiseBet`.
"""

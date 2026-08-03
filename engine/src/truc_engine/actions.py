"""Accions que un jugador pot fer.

Jugar una carta, o moure's per l'escala del truc: pujar l'aposta, veure-la o
no veure-la. `PlayCard` i `RaiseBet` porten el camp discriminant `kind`, i
`Action` n'és la unió discriminada.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from truc_engine.betting import BET_LEVEL_LABEL, BetLevel
from truc_engine.cards import Card


class PlayCard(BaseModel):
    """Jugar una carta de la mà a la bassa en curs."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["play_card"] = "play_card"
    card: Card

    def __str__(self) -> str:
        return f"juga {self.card}"


class RaiseBet(BaseModel):
    """Pujar l'aposta al graó següent de l'escala.

    `level` és sempre el graó immediatament superior al que ja hi ha en joc
    (`next_bet()` d'`engine.betting`): les pujades han de ser graduals. Es
    porta explícit i no implícit perquè el missatge del protocol s'entengui
    sense recalcular regles, i perquè `apply_action()` rebutgi una acció
    construïda sobre una vista antiga.
    """

    model_config = ConfigDict(frozen=True)

    kind: Literal["raise_bet"] = "raise_bet"
    level: BetLevel

    def __str__(self) -> str:
        return f"canta {BET_LEVEL_LABEL[self.level]}"


class Accept(BaseModel):
    """Veure l'aposta pendent: puja el valor del truc i segueix la mà."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["accept"] = "accept"

    def __str__(self) -> str:
        return "veu"


class Decline(BaseModel):
    """No veure l'aposta pendent: s'acaba la mà a favor de qui l'ha cantada."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["decline"] = "decline"

    def __str__(self) -> str:
        return "no veu"


type Action = Annotated[PlayCard | RaiseBet | Accept | Decline, Field(discriminator="kind")]
"""Unió discriminada per `kind` de totes les accions."""

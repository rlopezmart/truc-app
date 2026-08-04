"""Accions que un jugador pot fer.

Jugar una carta, o moure's per les escales d'apostes: pujar el truc o
l'envit, veure'ls o no veure'ls. Cada acció porta el camp discriminant `kind`,
i `Action` n'és la unió discriminada.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from truc_engine.betting import ENVIT_LEVEL_LABEL, TRUC_LEVEL_LABEL, EnvitLevel, TrucLevel
from truc_engine.cards import Card


class PlayCard(BaseModel):
    """Jugar una carta de la mà a la bassa en curs."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["play_card"] = "play_card"
    card: Card

    def __str__(self) -> str:
        return f"juga {self.card}"


class RaiseTruc(BaseModel):
    """Pujar el truc al graó següent de l'escala.

    `level` és sempre el graó immediatament superior al que ja hi ha en joc
    (`next_truc()` d'`engine.betting`): les pujades del truc han de ser
    graduals. Es porta explícit i no implícit perquè el missatge del protocol
    s'entengui sense recalcular regles, i perquè `apply_action()` rebutgi una
    acció construïda sobre una vista antiga.
    """

    model_config = ConfigDict(frozen=True)

    kind: Literal["raise_truc"] = "raise_truc"
    level: TrucLevel

    def __str__(self) -> str:
        return f"canta {TRUC_LEVEL_LABEL[self.level]}"


class AcceptTruc(BaseModel):
    """Veure el truc pendent: puja el seu valor i segueix la mà."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["accept_truc"] = "accept_truc"

    def __str__(self) -> str:
        return "veu el truc"


class DeclineTruc(BaseModel):
    """No veure el truc pendent: s'acaba la mà a favor de qui l'ha cantat."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["decline_truc"] = "decline_truc"

    def __str__(self) -> str:
        return "no veu el truc"


class RaiseEnvit(BaseModel):
    """Pujar l'envit a un graó qualsevol per damunt de l'actual.

    A diferència del truc, les pujades d'envits no han de ser graduals:
    `level` pot ser qualsevol dels que retorna `envit_raises()`
    d'`engine.betting`, no necessàriament el graó immediatament superior.
    """

    model_config = ConfigDict(frozen=True)

    kind: Literal["raise_envit"] = "raise_envit"
    level: EnvitLevel

    def __str__(self) -> str:
        return f"canta {ENVIT_LEVEL_LABEL[self.level]}"


class AcceptEnvit(BaseModel):
    """Veure l'envit pendent: puja el seu valor i segueix la mà."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["accept_envit"] = "accept_envit"

    def __str__(self) -> str:
        return "veu l'envit"


class DeclineEnvit(BaseModel):
    """No veure l'envit pendent: la mà segueix, però qui l'ha cantat es
    guanyarà els punts al tancament."""

    model_config = ConfigDict(frozen=True)

    kind: Literal["decline_envit"] = "decline_envit"

    def __str__(self) -> str:
        return "no veu l'envit"


type Action = Annotated[
    PlayCard | RaiseTruc | AcceptTruc | DeclineTruc | RaiseEnvit | AcceptEnvit | DeclineEnvit,
    Field(discriminator="kind"),
]
"""Unió discriminada per `kind` de totes les accions."""

"""L'escala del truc.

Transcripció literal de la taula d'«Apostes en el truc» a
[docs/game-rules.md](../../../docs/game-rules.md). Si la taula del document i
aquesta constant discrepen, mana el document.

L'escala viu aquí, dins d'`engine`, i no a `content/`, pel mateix motiu que la
jerarquia de cartes a `hierarchy.py`: és una **regla**, no una dada de
configuració. Vegeu la decisió 007 a docs/decisions.md.
"""

from collections.abc import Mapping
from enum import StrEnum
from typing import Final


class TrucLevel(StrEnum):
    """Un graó de l'escala del truc, de menys a més valor."""

    NONE = "none"
    """Encara no s'ha cantat res. Val 1 punt."""

    TRUC = "truc"
    RETRUC = "retruc"
    VAL_NOU = "val_nou"

    VAL_TOT = "val_tot"
    """«Joc Fora» o «Val Tot»: val tants punts com la puntuació objectiu."""


TRUC_LADDER: Final[tuple[TrucLevel, ...]] = (
    TrucLevel.NONE,
    TrucLevel.TRUC,
    TrucLevel.RETRUC,
    TrucLevel.VAL_NOU,
    TrucLevel.VAL_TOT,
)
"""Els graons de l'escala, en ordre. Les pujades hi han d'anar una a una."""

TRUC_POINTS: Final[Mapping[TrucLevel, int]] = {
    TrucLevel.NONE: 1,
    TrucLevel.TRUC: 3,
    TrucLevel.RETRUC: 6,
    TrucLevel.VAL_NOU: 9,
}
"""Punts fixos de cada graó. `VAL_TOT` no hi és: val `target_score`, que no és una constant."""

TRUC_LEVEL_LABEL: Final[Mapping[TrucLevel, str]] = {
    TrucLevel.TRUC: "truc",
    TrucLevel.RETRUC: "retruc",
    TrucLevel.VAL_NOU: "val nou",
    TrucLevel.VAL_TOT: "val tot",
}
"""Com es diu cada graó en una frase. `TrucLevel.NONE` no hi és: no se'n parla mai pel seu nom."""


def next_truc(level: TrucLevel) -> TrucLevel | None:
    """El graó següent al de `level`, o `None` si ja és el darrer.

    Les pujades han de ser graduals: no es pot saltar cap graó.
    """
    index = TRUC_LADDER.index(level)
    if index + 1 >= len(TRUC_LADDER):
        return None
    return TRUC_LADDER[index + 1]


def truc_value(level: TrucLevel, target_score: int) -> int:
    """Els punts que val el truc de la mà si es guanya amb l'aposta a `level`."""
    if level is TrucLevel.VAL_TOT:
        return target_score
    return TRUC_POINTS[level]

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


class BetLevel(StrEnum):
    """Un graó de l'escala del truc, de menys a més valor."""

    NONE = "none"
    """Encara no s'ha cantat res. Val 1 punt."""

    TRUC = "truc"
    RETRUC = "retruc"
    VAL_NOU = "val_nou"

    VAL_TOT = "val_tot"
    """«Joc Fora» o «Val Tot»: val tants punts com la puntuació objectiu."""


BET_LADDER: Final[tuple[BetLevel, ...]] = (
    BetLevel.NONE,
    BetLevel.TRUC,
    BetLevel.RETRUC,
    BetLevel.VAL_NOU,
    BetLevel.VAL_TOT,
)
"""Els graons de l'escala, en ordre. Les pujades hi han d'anar una a una."""

BET_POINTS: Final[Mapping[BetLevel, int]] = {
    BetLevel.NONE: 1,
    BetLevel.TRUC: 3,
    BetLevel.RETRUC: 6,
    BetLevel.VAL_NOU: 9,
}
"""Punts fixos de cada graó. `VAL_TOT` no hi és: val `target_score`, que no és una constant."""

BET_LEVEL_LABEL: Final[Mapping[BetLevel, str]] = {
    BetLevel.TRUC: "truc",
    BetLevel.RETRUC: "retruc",
    BetLevel.VAL_NOU: "val nou",
    BetLevel.VAL_TOT: "val tot",
}
"""Com es diu cada graó en una frase. `BetLevel.NONE` no hi és: no se'n parla mai pel seu nom."""


def next_bet(level: BetLevel) -> BetLevel | None:
    """El graó següent al de `level`, o `None` si ja és el darrer.

    Les pujades han de ser graduals: no es pot saltar cap graó.
    """
    index = BET_LADDER.index(level)
    if index + 1 >= len(BET_LADDER):
        return None
    return BET_LADDER[index + 1]


def bet_value(level: BetLevel, target_score: int) -> int:
    """Els punts que val el truc de la mà si es guanya amb l'aposta a `level`."""
    if level is BetLevel.VAL_TOT:
        return target_score
    return BET_POINTS[level]

"""Les escales d'apostes: el truc i els envits.

Transcripció literal de les taules d'«Apostes en el truc» i «Apostes en els
envits» a [docs/game-rules.md](../../../docs/game-rules.md). Si les taules del
document i aquestes constants discrepen, mana el document.

Les escales viuen aquí, dins d'`engine`, i no a `content/`, pel mateix motiu
que la jerarquia de cartes a `hierarchy.py`: són una **regla**, no una dada de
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


class EnvitLevel(StrEnum):
    """Un graó de l'escala dels envits, de menys a més valor."""

    NONE = "none"
    """Encara no s'ha envidat res. Val 0 punts: si ningú aposta, no es juga a envits."""

    UN_PUNT = "un_punt"
    """«Envit un Punt»: graó fictici. Ningú el pot cantar; només s'hi arriba quan es
    rebutja la primera proposta d'envits, com a penalització per no acceptar-la."""

    ENVIT = "envit"
    JO_ENVIT = "jo_envit"
    DOS_MES = "dos_mes"

    LA_FALTA = "la_falta"
    """«Envit la Falta»: val la diferència entre `target_score` i la puntuació de qui
    va guanyant («la falta»). És el graó més alt de l'escala per posició, encara que
    el seu valor numèric pugui quedar per sota de `DOS_MES` si «la falta» és petita."""


ENVIT_LADDER: Final[tuple[EnvitLevel, ...]] = (
    EnvitLevel.NONE,
    EnvitLevel.UN_PUNT,
    EnvitLevel.ENVIT,
    EnvitLevel.JO_ENVIT,
    EnvitLevel.DOS_MES,
    EnvitLevel.LA_FALTA,
)
"""Els graons de l'escala, en ordre. A diferència del truc, les pujades no han de ser
graduals: es pot saltar directament a qualsevol graó per damunt de l'actual."""

ENVIT_POINTS: Final[Mapping[EnvitLevel, int]] = {
    EnvitLevel.NONE: 0,
    EnvitLevel.UN_PUNT: 1,
    EnvitLevel.ENVIT: 2,
    EnvitLevel.JO_ENVIT: 4,
    EnvitLevel.DOS_MES: 6,
}
"""Punts fixos de cada graó. `LA_FALTA` no hi és: val «la falta», que depèn del marcador."""

ENVIT_LEVEL_LABEL: Final[Mapping[EnvitLevel, str]] = {
    EnvitLevel.UN_PUNT: "envit un punt",
    EnvitLevel.ENVIT: "envit",
    EnvitLevel.JO_ENVIT: "jo envit",
    EnvitLevel.DOS_MES: "dos mes",
    EnvitLevel.LA_FALTA: "envit la falta",
}
"""Com es diu cada graó en una frase. `EnvitLevel.NONE` no hi és: no se'n parla mai pel
seu nom."""


def envit_value(level: EnvitLevel, target_score: int, scores: tuple[int, int]) -> int:
    """Els punts que val l'envit de la mà si es guanya amb l'aposta a `level`."""
    if level is EnvitLevel.LA_FALTA:
        return target_score - max(scores)
    return ENVIT_POINTS[level]


def envit_raises(
    level: EnvitLevel, *, target_score: int, scores: tuple[int, int]
) -> tuple[EnvitLevel, ...]:
    """Tots els graons per damunt de `level` que encara tenen sentit cantar.

    Les pujades d'envits no han de ser graduals: en principi hi ha tots els
    graons per damunt de `level`. `UN_PUNT` no hi surt mai: ningú el pot
    cantar, només s'hi arriba rebutjant la primera proposta.

    Com que *la falta* depèn del marcador, cap al final de la partida pot
    valer menys que un graó de valor fix. Quan és així, aquest graó deixa de
    ser una opció: no té sentit poder pujar a una aposta que val tant o més
    que apostar-ho tot. `LA_FALTA` sempre hi és, per petit que sigui el seu
    valor.
    """
    index = ENVIT_LADDER.index(level)
    rungs = (rung for rung in ENVIT_LADDER[index + 1 :] if rung is not EnvitLevel.UN_PUNT)
    falta_value = envit_value(EnvitLevel.LA_FALTA, target_score, scores)
    return tuple(
        rung
        for rung in rungs
        if rung is EnvitLevel.LA_FALTA or envit_value(rung, target_score, scores) < falta_value
    )


def declined_envit_level(level: EnvitLevel) -> EnvitLevel:
    """El graó que es paga quan es rebutja la pujada que hi havia pendent.

    `level` és el graó **ja acceptat** abans de la pujada rebutjada. Si encara
    era `NONE` —és la primera proposta de la mà la que es rebutja—, es paga
    `UN_PUNT`: la penalització per no acceptar-la. Si ja hi havia un graó en
    joc —es rebutja una contrapujada—, es paga aquest, sense cap graó fictici
    pel mig: a diferència del truc, aquí `UN_PUNT` només existeix per cobrir el
    cas que el punt de partida (`NONE`, 0 punts) no es pugui pagar.
    """
    return EnvitLevel.UN_PUNT if level is EnvitLevel.NONE else level

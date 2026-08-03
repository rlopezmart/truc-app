"""La baralla del Truc Balear.

Baralla espanyola sense dosos, vuits ni nous: 4 pals x 9 números = 36 cartes.
Vegeu la secció «Baralla» de [docs/game-rules.md](../../../docs/game-rules.md).

Els noms dels pals i dels números es mantenen en català perquè són vocabulari
del domini i així consten al glossari. Els identificadors (`Suit`, `Rank`,
`Card`, `DECK`) són en anglès, com mana la regla d'idiomes de `CLAUDE.md`.
"""

from enum import IntEnum, StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict


class Suit(StrEnum):
    """Pal de la carta."""

    OROS = "oros"
    COPES = "copes"
    ESPASES = "espases"
    BASTOS = "bastos"


class Rank(IntEnum):
    """Número de la carta.

    Els valors són el número imprès a la carta. No hi ha dos, vuit ni nou, i
    els números *no* impliquen cap ordre de força: la força la determina
    únicament la jerarquia de `hierarchy.py`.
    """

    AS = 1
    TRES = 3
    QUATRE = 4
    CINC = 5
    SIS = 6
    SET = 7
    DEU = 10
    ONZE = 11
    DOTZE = 12


class Card(BaseModel):
    """Una carta concreta de la baralla.

    Immutable i, per tant, comparable i utilitzable com a clau de diccionari.
    """

    model_config = ConfigDict(frozen=True)

    rank: Rank
    suit: Suit

    def __str__(self) -> str:
        # «de» s'apostrofa davant de vocal: d'oros, d'espases, però de copes.
        article = "d'" if self.suit.value[0] in "aeiou" else "de "
        return f"{self.rank.value} {article}{self.suit.value}"


DECK: Final[tuple[Card, ...]] = tuple(Card(rank=rank, suit=suit) for suit in Suit for rank in Rank)
"""Les 36 cartes de la baralla, en un ordre estable i arbitrari.

L'ordre d'aquesta tupla no té cap significat de joc: només serveix perquè
repartir amb una mateixa llavor doni sempre el mateix resultat.
"""

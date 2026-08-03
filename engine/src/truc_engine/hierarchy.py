"""Jerarquia de força de les cartes pel truc.

Transcripció literal de la taula de [docs/game-rules.md](../../../docs/game-rules.md).
Si la taula del document i aquesta constant discrepen, mana el document.

La jerarquia viu aquí, dins d'`engine`, i no a `content/`: és una **regla**, no
una dada de configuració, i l'invariant 1 de `CLAUDE.md` prohibeix que `engine`
llegeixi fitxers. Quan hi hagi una segona variant amb una jerarquia diferent,
serà el moment de moure-ho a dades i que les carregui algú de fora d'`engine`.
Vegeu la decisió 007 a docs/decisions.md.
"""

from typing import Final

from truc_engine.cards import DECK, Card, Rank, Suit


def _card(rank: Rank, suit: Suit) -> Card:
    return Card(rank=rank, suit=suit)


def _all_suits(rank: Rank) -> tuple[Card, ...]:
    return tuple(_card(rank, suit) for suit in Suit)


HIERARCHY: Final[tuple[tuple[Card, ...], ...]] = (
    (_card(Rank.ONZE, Suit.BASTOS),),
    (_card(Rank.DEU, Suit.OROS),),
    (_card(Rank.AS, Suit.ESPASES),),
    (_card(Rank.AS, Suit.BASTOS),),
    (_card(Rank.SET, Suit.ESPASES),),
    (_card(Rank.SET, Suit.OROS),),
    _all_suits(Rank.TRES),
    (_card(Rank.AS, Suit.COPES), _card(Rank.AS, Suit.OROS)),
    _all_suits(Rank.DOTZE),
    (
        _card(Rank.ONZE, Suit.ESPASES),
        _card(Rank.ONZE, Suit.COPES),
        _card(Rank.ONZE, Suit.OROS),
    ),
    (
        _card(Rank.DEU, Suit.BASTOS),
        _card(Rank.DEU, Suit.ESPASES),
        _card(Rank.DEU, Suit.COPES),
    ),
    (_card(Rank.SET, Suit.BASTOS), _card(Rank.SET, Suit.COPES)),
    _all_suits(Rank.SIS),
    _all_suits(Rank.CINC),
    _all_suits(Rank.QUATRE),
)
"""Les 15 posicions de la jerarquia, de la més forta a la més fluixa.

Les cartes que comparteixen posició són igual de fortes entre elles: si les
dues cartes d'una bassa ocupen la mateixa posició, la bassa acaba en empat.
"""

_STRENGTH: Final[dict[Card, int]] = {
    card: position for position, group in enumerate(HIERARCHY, start=1) for card in group
}


def strength(card: Card) -> int:
    """Posició de la carta a la jerarquia, d'1 (la més forta) a 15.

    Atenció al sentit: **com més petit el número, més forta la carta**. Dues
    cartes amb la mateixa força empaten.
    """
    return _STRENGTH[card]


# Xarxa de seguretat: si algú edita `HIERARCHY` i s'hi deixa una carta o n'hi
# repeteix una, el paquet peta en importar-se i no pas a mig joc. La prova de
# `test_hierarchy.py` cobreix el mateix, però aquí no costa res.
if len(_STRENGTH) != len(DECK):  # pragma: no cover
    msg = (
        f"La jerarquia cobreix {len(_STRENGTH)} cartes i la baralla en té "
        f"{len(DECK)}. Han de coincidir exactament."
    )
    raise RuntimeError(msg)

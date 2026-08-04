"""El càlcul del valor d'envits d'una mà de tres cartes.

Transcripció literal de la taula i les regles de «Càlcul dels envits» a
[docs/game-rules.md](../../../docs/game-rules.md). Si la taula del document i
aquesta constant discrepen, mana el document.

Viu aquí, dins d'`engine`, i no a `content/`, pel mateix motiu que la
jerarquia de cartes a `hierarchy.py` i l'escala d'apostes a `betting.py`: és
una **regla**, no una dada de configuració. Vegeu la decisió 007 a
docs/decisions.md.
"""

from typing import Final

from pydantic import BaseModel, ConfigDict

from truc_engine.cards import DECK, Card, Rank, Suit


def _card(rank: Rank, suit: Suit) -> Card:
    return Card(rank=rank, suit=suit)


def _all_suits(rank: Rank, value: int) -> dict[Card, int]:
    return {_card(rank, suit): value for suit in Suit}


ENVIT_VALUE: Final[dict[Card, int]] = {
    _card(Rank.ONZE, Suit.BASTOS): 8,
    _card(Rank.DEU, Suit.OROS): 7,
    **_all_suits(Rank.SET, 7),
    **_all_suits(Rank.SIS, 6),
    **_all_suits(Rank.CINC, 5),
    **_all_suits(Rank.QUATRE, 4),
    **_all_suits(Rank.TRES, 3),
    **_all_suits(Rank.AS, 1),
    **_all_suits(Rank.DOTZE, 0),
    _card(Rank.ONZE, Suit.ESPASES): 0,
    _card(Rank.ONZE, Suit.COPES): 0,
    _card(Rank.ONZE, Suit.OROS): 0,
    _card(Rank.DEU, Suit.BASTOS): 0,
    _card(Rank.DEU, Suit.ESPASES): 0,
    _card(Rank.DEU, Suit.COPES): 0,
}
"""El valor d'envits de cada carta, d'1 a 36. Transcripció literal de la taula."""

# Xarxa de seguretat: si algú edita `ENVIT_VALUE` i s'hi deixa una carta o n'hi
# repeteix una, el paquet peta en importar-se i no pas a mig joc. Vegeu la
# mateixa comprovació a `hierarchy.py`.
if len(ENVIT_VALUE) != len(DECK):  # pragma: no cover
    msg = (
        f"ENVIT_VALUE cobreix {len(ENVIT_VALUE)} cartes i la baralla en té "
        f"{len(DECK)}. Han de coincidir exactament."
    )
    raise RuntimeError(msg)

MATCHES_ALL: Final[frozenset[Card]] = frozenset(
    {_card(Rank.ONZE, Suit.BASTOS), _card(Rank.DEU, Suit.OROS)}
)
"""L'onze de bastos i el deu d'oros: lliguen amb qualsevol carta, elles incloses."""

PAIR_INDEXES: Final[tuple[tuple[int, int], ...]] = ((0, 1), (0, 2), (1, 2))
"""Les tres parelles possibles de 3 cartes, en un ordre estable.

Determina l'ordre de desempat quan dues parelles fan el mateix valor
(invariant 1 de `CLAUDE.md`: mateix estat, mateix resultat, sempre)."""


def lliga(a: Card, b: Card) -> bool:
    """Si dues cartes *lliguen*: mateix pal, o que una de les dues sigui universal.

    *Lligar* és una relació bidireccional: l'onze de bastos i el deu d'oros
    lliguen amb totes les cartes, elles incloses entre si.
    """
    return a.suit == b.suit or a in MATCHES_ALL or b in MATCHES_ALL


class EnvitPair(BaseModel):
    """Les cartes que fan un valor d'envits, i el valor que fan.

    `cards` en té dues quan la parella *lliga*: totes dues hi compten. Quan no
    lliga, només compta la de valor més alt (game-rules.md: «el valor d'envits
    de la carta que té màxim valor»), i `cards` en té només una —l'altra no hi
    ha jugat cap paper i no es mostra mai."""

    model_config = ConfigDict(frozen=True)

    cards: tuple[Card, ...]
    value: int


def pair_value(a: Card, b: Card) -> int:
    """El valor d'envits d'una parella de cartes.

    20 més la suma dels seus valors si lliguen; si no, el valor més alt de
    les dues soles.
    """
    if lliga(a, b):
        return 20 + ENVIT_VALUE[a] + ENVIT_VALUE[b]
    return max(ENVIT_VALUE[a], ENVIT_VALUE[b])


def contributing_cards(a: Card, b: Card) -> tuple[Card, ...]:
    """Les cartes que realment fan el valor de `pair_value(a, b)`.

    Si lliguen, totes dues: el valor és la suma de les dues. Si no, només la
    de valor més alt: l'altra no hi compta per a res i no s'ha de mostrar mai
    com si hi hagués aportat res. Un empat de valor es desempata cap a `a`,
    perquè el resultat sigui determinista (invariant 1 de `CLAUDE.md`).
    """
    if lliga(a, b):
        return (a, b)
    return (a,) if ENVIT_VALUE[a] >= ENVIT_VALUE[b] else (b,)


def _pairs(cards: tuple[Card, ...]) -> tuple[EnvitPair, ...]:
    return tuple(
        EnvitPair(
            cards=contributing_cards(cards[i], cards[j]),
            value=pair_value(cards[i], cards[j]),
        )
        for i, j in PAIR_INDEXES
    )


def best_envit(cards: tuple[Card, ...]) -> EnvitPair:
    """La parella de valor màxim entre les tres possibles d'una mà.

    És la puntuació d'envits intrínseca del jugador per aquesta mà. Un empat
    de valor es desempata per `PAIR_INDEXES`, sempre la mateixa parella.
    """
    return max(_pairs(cards), key=lambda pair: pair.value)


def minimal_winning_pair(cards: tuple[Card, ...], *, beat: int, allow_tie: bool) -> EnvitPair:
    """La parella de valor més baix que encara guanya `beat`.

    Al recompte, qui respon no ha d'ensenyar la seva millor parella: n'hi ha
    prou amb una que superi (o, si `allow_tie` és cert perquè és la mà,
    iguali) el valor mostrat per l'obridor. Assumeix que n'hi ha almenys una
    que guanya; cridar-la sense que sigui així és un error de qui l'invoca.
    """
    qualifying = [
        pair for pair in _pairs(cards) if pair.value > beat or (allow_tie and pair.value == beat)
    ]
    if not qualifying:
        msg = f"Cap parella de {cards} supera {beat} (allow_tie={allow_tie})."
        raise ValueError(msg)
    return min(qualifying, key=lambda pair: pair.value)

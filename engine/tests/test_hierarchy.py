"""Proves de la jerarquia de força.

La taula de docs/game-rules.md és la font de veritat. Aquestes proves la
transcriuen a mà, de manera independent de `hierarchy.py`: si algú toca la
constant sense tocar el document (o a l'inrevés), aquí ha de petar.
"""

import pytest

from truc_engine.cards import DECK, Card, Rank, Suit
from truc_engine.hierarchy import HIERARCHY, strength


def _card(rank: Rank, suit: Suit) -> Card:
    return Card(rank=rank, suit=suit)


def test_hierarchy_covers_every_card_exactly_once() -> None:
    covered = [card for group in HIERARCHY for card in group]
    assert len(covered) == len(DECK)
    assert set(covered) == set(DECK)


def test_hierarchy_has_fifteen_positions() -> None:
    assert len(HIERARCHY) == 15


@pytest.mark.parametrize(
    ("position", "size"),
    [
        (1, 1),  # onze de bastos
        (2, 1),  # deu d'oros
        (3, 1),  # as d'espases
        (4, 1),  # as de bastos
        (5, 1),  # set d'espases
        (6, 1),  # set d'oros
        (7, 4),  # tresos
        (8, 2),  # as de copes i as d'oros
        (9, 4),  # dotzes
        (10, 3),  # onzes d'espases, copes i oros
        (11, 3),  # deus de bastos, espases i copes
        (12, 2),  # sets de bastos i copes
        (13, 4),  # sisos
        (14, 4),  # cincs
        (15, 4),  # quatres
    ],
)
def test_each_position_has_the_documented_number_of_cards(position: int, size: int) -> None:
    assert len(HIERARCHY[position - 1]) == size


@pytest.mark.parametrize(
    ("card", "position"),
    [
        (_card(Rank.ONZE, Suit.BASTOS), 1),
        (_card(Rank.DEU, Suit.OROS), 2),
        (_card(Rank.AS, Suit.ESPASES), 3),
        (_card(Rank.AS, Suit.BASTOS), 4),
        (_card(Rank.SET, Suit.ESPASES), 5),
        (_card(Rank.SET, Suit.OROS), 6),
        (_card(Rank.TRES, Suit.COPES), 7),
        (_card(Rank.AS, Suit.OROS), 8),
        (_card(Rank.DOTZE, Suit.BASTOS), 9),
        (_card(Rank.ONZE, Suit.ESPASES), 10),
        (_card(Rank.DEU, Suit.COPES), 11),
        (_card(Rank.SET, Suit.COPES), 12),
        (_card(Rank.SIS, Suit.OROS), 13),
        (_card(Rank.CINC, Suit.BASTOS), 14),
        (_card(Rank.QUATRE, Suit.ESPASES), 15),
    ],
)
def test_documented_cards_sit_at_their_documented_position(card: Card, position: int) -> None:
    assert strength(card) == position


def test_the_two_manilles_beat_every_other_card() -> None:
    """L'onze de bastos i el deu d'oros són les dues cartes més fortes."""
    onze_bastos = _card(Rank.ONZE, Suit.BASTOS)
    deu_oros = _card(Rank.DEU, Suit.OROS)
    for card in DECK:
        if card not in (onze_bastos, deu_oros):
            assert strength(onze_bastos) < strength(card)
            assert strength(deu_oros) < strength(card)
    assert strength(onze_bastos) < strength(deu_oros)


def test_cards_sharing_a_position_are_equally_strong() -> None:
    """Els tresos empaten entre ells, i el mateix per a la resta de grups."""
    for group in HIERARCHY:
        strengths = {strength(card) for card in group}
        assert len(strengths) == 1


def test_the_false_sevens_are_much_weaker_than_the_real_ones() -> None:
    assert strength(_card(Rank.SET, Suit.ESPASES)) < strength(_card(Rank.SET, Suit.BASTOS))
    assert strength(_card(Rank.SET, Suit.OROS)) < strength(_card(Rank.SET, Suit.COPES))


def test_the_false_aces_are_weaker_than_the_real_ones() -> None:
    assert strength(_card(Rank.AS, Suit.ESPASES)) < strength(_card(Rank.AS, Suit.OROS))
    assert strength(_card(Rank.AS, Suit.BASTOS)) < strength(_card(Rank.AS, Suit.COPES))


def test_strength_is_defined_for_every_card_in_the_deck() -> None:
    assert all(1 <= strength(card) <= 15 for card in DECK)

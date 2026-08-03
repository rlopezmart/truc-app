"""Proves de la baralla."""

import pytest
from pydantic import ValidationError

from truc_engine.cards import DECK, Card, Rank, Suit


def test_deck_has_thirty_six_cards() -> None:
    assert len(DECK) == 36


def test_deck_has_no_duplicates() -> None:
    assert len(set(DECK)) == len(DECK)


def test_deck_is_every_rank_in_every_suit() -> None:
    expected = {Card(rank=rank, suit=suit) for suit in Suit for rank in Rank}
    assert set(DECK) == expected


@pytest.mark.parametrize("absent", [2, 8, 9])
def test_deck_omits_twos_eights_and_nines(absent: int) -> None:
    assert absent not in {rank.value for rank in Rank}


def test_cards_are_immutable() -> None:
    card = Card(rank=Rank.AS, suit=Suit.ESPASES)
    with pytest.raises(ValidationError):
        card.rank = Rank.TRES


def test_cards_are_comparable_by_value() -> None:
    assert Card(rank=Rank.AS, suit=Suit.ESPASES) == Card(rank=Rank.AS, suit=Suit.ESPASES)
    assert Card(rank=Rank.AS, suit=Suit.ESPASES) != Card(rank=Rank.AS, suit=Suit.BASTOS)


def test_cards_are_hashable() -> None:
    assert (
        len({Card(rank=Rank.AS, suit=Suit.ESPASES)} | {Card(rank=Rank.AS, suit=Suit.ESPASES)}) == 1
    )


def test_card_renders_in_catalan() -> None:
    assert str(Card(rank=Rank.ONZE, suit=Suit.BASTOS)) == "11 de bastos"

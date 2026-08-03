"""Proves de la resolució d'una bassa."""

import pytest
from engine.tests.conftest import card

from truc_engine.cards import Rank, Suit
from truc_engine.state import PlayedCard, Seat
from truc_engine.tricks import resolve_trick


def _trick(
    first: tuple[Seat, Rank, Suit], second: tuple[Seat, Rank, Suit]
) -> tuple[PlayedCard, ...]:
    return (
        PlayedCard(seat=first[0], card=card(first[1], first[2])),
        PlayedCard(seat=second[0], card=card(second[1], second[2])),
    )


def test_the_stronger_card_wins_regardless_of_play_order() -> None:
    played = _trick((0, Rank.QUATRE, Suit.OROS), (1, Rank.ONZE, Suit.BASTOS))
    assert resolve_trick(played) == 1

    played = _trick((0, Rank.ONZE, Suit.BASTOS), (1, Rank.QUATRE, Suit.OROS))
    assert resolve_trick(played) == 0


def test_two_cards_of_the_same_position_tie() -> None:
    played = _trick((0, Rank.TRES, Suit.OROS), (1, Rank.TRES, Suit.COPES))
    assert resolve_trick(played) is None


def test_the_two_manilles_do_not_tie_with_each_other() -> None:
    """L'onze de bastos i el deu d'oros ocupen posicions diferents."""
    played = _trick((0, Rank.DEU, Suit.OROS), (1, Rank.ONZE, Suit.BASTOS))
    assert resolve_trick(played) == 1


def test_a_false_seven_loses_to_a_real_one() -> None:
    played = _trick((0, Rank.SET, Suit.COPES), (1, Rank.SET, Suit.OROS))
    assert resolve_trick(played) == 1


def test_the_two_false_sevens_tie_with_each_other() -> None:
    played = _trick((0, Rank.SET, Suit.COPES), (1, Rank.SET, Suit.BASTOS))
    assert resolve_trick(played) is None


def test_the_two_false_aces_tie_with_each_other() -> None:
    played = _trick((0, Rank.AS, Suit.COPES), (1, Rank.AS, Suit.OROS))
    assert resolve_trick(played) is None


@pytest.mark.parametrize("rank", [Rank.TRES, Rank.DOTZE, Rank.SIS, Rank.CINC, Rank.QUATRE])
def test_ranks_that_share_a_position_across_suits_tie(rank: Rank) -> None:
    played = _trick((0, rank, Suit.OROS), (1, rank, Suit.COPES))
    assert resolve_trick(played) is None

"""Proves del càlcul del valor d'envits: `envit.py`.

La taula de valors i els quatre exemples resolts són a la secció «Càlcul dels
envits» de [docs/game-rules.md](../../../docs/game-rules.md). Aquest fitxer
els compara línia a línia, igual que `test_hierarchy.py` fa amb la jerarquia
de cartes.
"""

import pytest
from engine.tests.conftest import card

from truc_engine.cards import DECK, Card, Rank, Suit
from truc_engine.envit import (
    ENVIT_VALUE,
    MATCHES_ALL,
    PAIR_INDEXES,
    EnvitPair,
    best_envit,
    contributing_cards,
    lliga,
    minimal_winning_pair,
    pair_value,
)

_ONZE_BASTOS = card(Rank.ONZE, Suit.BASTOS)
_DEU_OROS = card(Rank.DEU, Suit.OROS)


# --------------------------------------------------------------------------
# La taula de valors.
# --------------------------------------------------------------------------


def test_envit_value_covers_every_card_exactly_once() -> None:
    assert len(ENVIT_VALUE) == len(DECK)
    assert set(ENVIT_VALUE) == set(DECK)


@pytest.mark.parametrize(
    ("cards", "value"),
    [
        ((card(Rank.ONZE, Suit.BASTOS),), 8),
        ((card(Rank.DEU, Suit.OROS),), 7),
        (tuple(card(Rank.SET, suit) for suit in Suit), 7),
        (tuple(card(Rank.SIS, suit) for suit in Suit), 6),
        (tuple(card(Rank.CINC, suit) for suit in Suit), 5),
        (tuple(card(Rank.QUATRE, suit) for suit in Suit), 4),
        (tuple(card(Rank.TRES, suit) for suit in Suit), 3),
        (tuple(card(Rank.AS, suit) for suit in Suit), 1),
        (tuple(card(Rank.DOTZE, suit) for suit in Suit), 0),
        (
            (
                card(Rank.ONZE, Suit.ESPASES),
                card(Rank.ONZE, Suit.COPES),
                card(Rank.ONZE, Suit.OROS),
            ),
            0,
        ),
        (
            (
                card(Rank.DEU, Suit.BASTOS),
                card(Rank.DEU, Suit.ESPASES),
                card(Rank.DEU, Suit.COPES),
            ),
            0,
        ),
    ],
)
def test_envit_value_matches_the_table_in_the_rules(cards: tuple[Card, ...], value: int) -> None:
    for one in cards:
        assert ENVIT_VALUE[one] == value


# --------------------------------------------------------------------------
# Lligar.
# --------------------------------------------------------------------------


def test_matches_all_is_the_two_manilles() -> None:
    assert {_ONZE_BASTOS, _DEU_OROS} == MATCHES_ALL


def test_same_suit_cards_match() -> None:
    assert lliga(card(Rank.AS, Suit.COPES), card(Rank.SIS, Suit.COPES))


def test_different_suit_cards_do_not_match() -> None:
    assert not lliga(card(Rank.AS, Suit.COPES), card(Rank.SIS, Suit.OROS))


def test_the_manilles_match_every_card_including_each_other() -> None:
    for other in DECK:
        assert lliga(_ONZE_BASTOS, other)
        assert lliga(_DEU_OROS, other)
    assert lliga(_ONZE_BASTOS, _DEU_OROS)


def test_matching_is_symmetric() -> None:
    for a in DECK:
        for b in DECK:
            assert lliga(a, b) == lliga(b, a)


# --------------------------------------------------------------------------
# Valor d'una parella.
# --------------------------------------------------------------------------


def test_a_matching_pair_is_worth_twenty_plus_the_sum() -> None:
    a, b = card(Rank.AS, Suit.BASTOS), card(Rank.SIS, Suit.BASTOS)
    assert pair_value(a, b) == 20 + ENVIT_VALUE[a] + ENVIT_VALUE[b]


def test_a_non_matching_pair_is_worth_the_higher_card() -> None:
    a, b = card(Rank.AS, Suit.COPES), card(Rank.SIS, Suit.OROS)
    assert pair_value(a, b) == max(ENVIT_VALUE[a], ENVIT_VALUE[b])


# --------------------------------------------------------------------------
# Quines cartes fan realment el valor d'una parella.
# --------------------------------------------------------------------------


def test_a_matching_pair_is_made_of_both_cards() -> None:
    a, b = card(Rank.AS, Suit.BASTOS), card(Rank.SIS, Suit.BASTOS)
    assert contributing_cards(a, b) == (a, b)


def test_a_non_matching_pair_is_made_of_only_the_higher_card() -> None:
    """L'altra carta no hi ha comptat per a res: no s'ha de mostrar mai."""
    a, b = card(Rank.SIS, Suit.OROS), card(Rank.AS, Suit.COPES)
    assert contributing_cards(a, b) == (a,)
    a, b = card(Rank.AS, Suit.COPES), card(Rank.SIS, Suit.OROS)
    assert contributing_cards(a, b) == (b,)


def test_a_non_matching_tie_breaks_towards_the_first_card() -> None:
    a, b = card(Rank.SIS, Suit.OROS), card(Rank.SIS, Suit.BASTOS)
    assert contributing_cards(a, b) == (a,)


def test_the_manilles_always_match_so_contributing_cards_is_always_both() -> None:
    for other in DECK:
        assert contributing_cards(_ONZE_BASTOS, other) == (_ONZE_BASTOS, other)


# --------------------------------------------------------------------------
# Els quatre exemples resolts del document.
# --------------------------------------------------------------------------


def test_as_and_six_of_bastos_with_a_seven_of_copes_scores_27() -> None:
    hand = (card(Rank.AS, Suit.BASTOS), card(Rank.SIS, Suit.BASTOS), card(Rank.SET, Suit.COPES))
    assert best_envit(hand).value == 27


def test_three_sixes_scores_six() -> None:
    hand = (card(Rank.SIS, Suit.OROS), card(Rank.SIS, Suit.BASTOS), card(Rank.SIS, Suit.COPES))
    assert best_envit(hand).value == 6


def test_onze_bastos_with_any_two_others_scores_28() -> None:
    hand = (_ONZE_BASTOS, card(Rank.DEU, Suit.COPES), card(Rank.ONZE, Suit.COPES))
    assert best_envit(hand).value == 28


def test_deu_oros_and_seven_of_copes_scores_34() -> None:
    hand = (_DEU_OROS, card(Rank.DEU, Suit.COPES), card(Rank.SET, Suit.COPES))
    assert best_envit(hand).value == 34


# --------------------------------------------------------------------------
# La millor parella: desempat determinista.
# --------------------------------------------------------------------------


def test_best_envit_picks_the_highest_value_pair() -> None:
    hand = (card(Rank.AS, Suit.BASTOS), card(Rank.SIS, Suit.BASTOS), card(Rank.SET, Suit.COPES))
    best = best_envit(hand)
    assert isinstance(best, EnvitPair)
    assert best.value == 27
    assert set(best.cards) == {card(Rank.AS, Suit.BASTOS), card(Rank.SIS, Suit.BASTOS)}


def test_ties_between_pairs_break_towards_the_first_pair_index() -> None:
    """Tres sisos: les tres parelles valen 6, cap no lliga. Sempre guanya la
    0-1, i com que no lliguen només compta la primera de les dues cartes."""
    hand = (card(Rank.SIS, Suit.OROS), card(Rank.SIS, Suit.BASTOS), card(Rank.SIS, Suit.COPES))
    i, _ = PAIR_INDEXES[0]
    assert best_envit(hand).cards == (hand[i],)


def test_best_envit_is_deterministic() -> None:
    hand = (card(Rank.AS, Suit.BASTOS), card(Rank.SIS, Suit.BASTOS), card(Rank.SET, Suit.COPES))
    assert best_envit(hand) == best_envit(hand)


def test_best_envit_shows_a_single_card_when_no_pair_matches() -> None:
    """Tres pals diferents, cap manilla: cap parella lliga."""
    hand = (
        card(Rank.AS, Suit.OROS),
        card(Rank.SIS, Suit.ESPASES),
        card(Rank.DOTZE, Suit.COPES),
    )
    best = best_envit(hand)
    assert best.value == 6
    assert best.cards == (card(Rank.SIS, Suit.ESPASES),)


# --------------------------------------------------------------------------
# La parella mínima que guanya.
# --------------------------------------------------------------------------


def test_minimal_winning_pair_picks_the_lowest_that_still_beats() -> None:
    """Amb l'onze de bastos i l'as de copes fent 29, i amb el sis fent 34, la
    mínima parella que supera 20 és la de 29, no la millor (34)."""
    hand = (_ONZE_BASTOS, card(Rank.AS, Suit.COPES), card(Rank.SIS, Suit.ESPASES))
    assert best_envit(hand).value == 34
    winner = minimal_winning_pair(hand, beat=20, allow_tie=False)
    assert winner.value == 29


def test_minimal_winning_pair_requires_strictly_more_without_allow_tie() -> None:
    hand = (card(Rank.SIS, Suit.OROS), card(Rank.SIS, Suit.BASTOS), card(Rank.SIS, Suit.COPES))
    with pytest.raises(ValueError, match="supera"):
        minimal_winning_pair(hand, beat=6, allow_tie=False)


def test_minimal_winning_pair_accepts_a_tie_when_allowed() -> None:
    hand = (card(Rank.SIS, Suit.OROS), card(Rank.SIS, Suit.BASTOS), card(Rank.SIS, Suit.COPES))
    winner = minimal_winning_pair(hand, beat=6, allow_tie=True)
    assert winner.value == 6


def test_minimal_winning_pair_raises_when_nothing_qualifies() -> None:
    hand = (
        card(Rank.DOTZE, Suit.OROS),
        card(Rank.DOTZE, Suit.BASTOS),
        card(Rank.DOTZE, Suit.COPES),
    )
    with pytest.raises(ValueError, match="supera"):
        minimal_winning_pair(hand, beat=99, allow_tie=True)

"""Proves de la resolució de la mà.

Les cinc condicions de docs/game-rules.md han de cobrir totes les seqüències de
basses possibles, sense buits (cap seqüència completa sense guanyador) ni
solapaments (cap seqüència amb dos guanyadors). Aquí es comprova recorrent-les
totes, no pas amb exemples triats a dit.
"""

from itertools import product

import pytest

from truc_engine.scoring import TrickResults, hand_winner
from truc_engine.state import NUM_SEATS, Seat

_RESULTS: tuple[Seat | None, ...] = (0, 1, None)


def _all_sequences(length: int) -> list[TrickResults]:
    return [tuple(seq) for seq in product(_RESULTS, repeat=length)]


@pytest.mark.parametrize("hand_leader", [0, 1])
def test_a_hand_is_never_decided_after_one_trick(hand_leader: Seat) -> None:
    for results in _all_sequences(1):
        assert hand_winner(results, hand_leader) is None


@pytest.mark.parametrize("hand_leader", [0, 1])
def test_every_full_hand_has_exactly_one_winner(hand_leader: Seat) -> None:
    for results in _all_sequences(3):
        assert hand_winner(results, hand_leader) in (0, 1)


@pytest.mark.parametrize("hand_leader", [0, 1])
def test_a_decision_is_never_reversed_by_a_later_trick(hand_leader: Seat) -> None:
    """Si una mà queda decidida a la segona bassa, la tercera no la pot canviar."""
    for results in _all_sequences(2):
        early = hand_winner(results, hand_leader)
        if early is None:
            continue
        for extra in _RESULTS:
            assert hand_winner((*results, extra), hand_leader) == early


@pytest.mark.parametrize("hand_leader", [0, 1])
def test_the_winner_is_one_of_the_seats_at_the_table(hand_leader: Seat) -> None:
    for length in (1, 2, 3):
        for results in _all_sequences(length):
            winner = hand_winner(results, hand_leader)
            assert winner is None or winner in range(NUM_SEATS)


# --------------------------------------------------------------------------
# Les cinc condicions, una per una, tal com surten al document.
# --------------------------------------------------------------------------


def test_winning_two_tricks_wins_the_hand() -> None:
    assert hand_winner((0, 0), hand_leader=1) == 0
    assert hand_winner((0, 1, 0), hand_leader=1) == 0
    assert hand_winner((1, 0, 0), hand_leader=1) == 0


def test_winning_the_first_trick_and_tying_another_wins_the_hand() -> None:
    assert hand_winner((0, None), hand_leader=1) == 0
    assert hand_winner((0, 1, None), hand_leader=1) == 0


def test_tying_the_first_trick_and_winning_the_second_wins_the_hand() -> None:
    assert hand_winner((None, 0), hand_leader=1) == 0


def test_tying_the_first_two_tricks_and_winning_the_third_wins_the_hand() -> None:
    assert hand_winner((None, None, 0), hand_leader=1) == 0


def test_three_ties_give_the_hand_to_whoever_led_the_first_trick() -> None:
    assert hand_winner((None, None, None), hand_leader=0) == 0
    assert hand_winner((None, None, None), hand_leader=1) == 1


# --------------------------------------------------------------------------
# Casos que encara no decideixen res.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "results",
    [
        (0,),
        (1,),
        (None,),
        (0, 1),  # una cadascú: cal la tercera bassa
        (1, 0),
        (None, None),  # dos empats: cal la tercera bassa
    ],
)
def test_undecided_sequences_return_none(results: TrickResults) -> None:
    assert hand_winner(results, hand_leader=0) is None


def test_the_hand_leader_only_matters_when_all_three_tricks_tie() -> None:
    for results in _all_sequences(3):
        if results == (None, None, None):
            continue
        assert hand_winner(results, 0) == hand_winner(results, 1)

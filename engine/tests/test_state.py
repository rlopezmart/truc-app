"""Proves dels tipus d'estat."""

import pytest
from pydantic import ValidationError

from truc_engine.actions import PlayCard
from truc_engine.cards import Card, Rank, Suit
from truc_engine.state import (
    CARDS_PER_HAND,
    DEFAULT_TARGET_SCORE,
    NUM_SEATS,
    TRICKS_PER_HAND,
    GameState,
    Phase,
    PlayedCard,
    Trick,
    opponent,
)

_AS_ESPASES = Card(rank=Rank.AS, suit=Suit.ESPASES)
_TRES_COPES = Card(rank=Rank.TRES, suit=Suit.COPES)


def _state() -> GameState:
    return GameState(
        target_score=DEFAULT_TARGET_SCORE,
        scores=(0, 0),
        hand_number=1,
        hand_leader=0,
        leader=0,
        to_act=0,
        holdings=((_AS_ESPASES,), (_TRES_COPES,)),
        dealt=((_AS_ESPASES,), (_TRES_COPES,)),
        current_trick=(),
        tricks=(),
        phase=Phase.PLAYING,
    )


def test_constants_match_the_rules() -> None:
    assert NUM_SEATS == 2
    assert CARDS_PER_HAND == 3
    assert TRICKS_PER_HAND == 3
    assert DEFAULT_TARGET_SCORE == 24


@pytest.mark.parametrize(("seat", "other"), [(0, 1), (1, 0)])
def test_opponent_swaps_the_two_seats(seat: int, other: int) -> None:
    assert opponent(seat) == other


def test_game_state_is_immutable() -> None:
    state = _state()
    with pytest.raises(ValidationError):
        state.to_act = 1


def test_game_state_defaults_have_no_winners() -> None:
    state = _state()
    assert state.truc_winner is None
    assert state.game_winner is None


def test_trick_winner_is_optional_to_allow_ties() -> None:
    tie = Trick(
        played=(
            PlayedCard(seat=0, card=_AS_ESPASES),
            PlayedCard(seat=1, card=_TRES_COPES),
        ),
        winner=None,
    )
    assert tie.winner is None


def test_play_card_carries_its_discriminator() -> None:
    action = PlayCard(card=_AS_ESPASES)
    assert action.kind == "play_card"
    assert str(action) == "juga 1 d'espases"

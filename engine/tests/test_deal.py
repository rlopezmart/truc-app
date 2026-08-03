"""Proves de repartir i de començar mans."""

import pytest
from engine.tests.conftest import seeded

from truc_engine.cards import DECK
from truc_engine.deal import new_game, start_hand
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import CARDS_PER_HAND, DEFAULT_TARGET_SCORE, GameState, Phase


def _play_out_hand(state: GameState) -> GameState:
    """Juga la mà sencera triant sempre la primera acció legal."""
    while state.phase is Phase.PLAYING:
        state = apply_action(state, legal_actions(state)[0])
    return state


def test_a_new_game_starts_with_three_cards_each() -> None:
    state = new_game(seeded())
    assert len(state.holdings[0]) == CARDS_PER_HAND
    assert len(state.holdings[1]) == CARDS_PER_HAND


def test_nobody_is_dealt_the_same_card_as_the_opponent() -> None:
    for seed in range(200):
        state = new_game(seeded(seed))
        assert not set(state.holdings[0]) & set(state.holdings[1])


def test_every_dealt_card_comes_from_the_deck() -> None:
    state = new_game(seeded())
    assert set(state.holdings[0]) | set(state.holdings[1]) <= set(DECK)


def test_a_new_game_starts_at_zero_and_is_ready_to_play() -> None:
    state = new_game(seeded())
    assert state.scores == (0, 0)
    assert state.hand_number == 1
    assert state.phase is Phase.PLAYING
    assert state.target_score == DEFAULT_TARGET_SCORE
    assert state.game_winner is None


def test_the_same_seed_always_deals_the_same_cards() -> None:
    assert new_game(seeded(7)) == new_game(seeded(7))


def test_different_seeds_deal_different_cards() -> None:
    assert new_game(seeded(1)) != new_game(seeded(2))


def test_the_first_leader_is_configurable() -> None:
    assert new_game(seeded(), first_leader=1).to_act == 1
    assert new_game(seeded(), first_leader=1).hand_leader == 1


def test_the_target_score_is_configurable() -> None:
    assert new_game(seeded(), target_score=12).target_score == 12


@pytest.mark.parametrize("target", [0, -1])
def test_a_game_needs_a_positive_target_score(target: int) -> None:
    with pytest.raises(ValueError, match="puntuació objectiu"):
        new_game(seeded(), target_score=target)


def test_a_game_needs_a_seat_that_exists() -> None:
    with pytest.raises(ValueError, match="seient"):
        new_game(seeded(), first_leader=2)


def test_the_lead_rotates_between_hands() -> None:
    first = _play_out_hand(new_game(seeded(), first_leader=0))
    assert first.hand_leader == 0

    second = start_hand(first, seeded(1))
    assert second.hand_leader == 1
    assert second.to_act == 1

    third = start_hand(_play_out_hand(second), seeded(2))
    assert third.hand_leader == 0


def test_a_new_hand_clears_the_table_but_keeps_the_score() -> None:
    state = _play_out_hand(new_game(seeded(3)))
    scores_before = state.scores
    fresh = start_hand(state, seeded(4))
    assert fresh.phase is Phase.PLAYING
    assert fresh.tricks == ()
    assert fresh.current_trick == ()
    assert fresh.hand_winner is None
    assert fresh.hand_number == state.hand_number + 1
    assert fresh.scores == scores_before


def test_you_cannot_deal_over_a_hand_in_progress() -> None:
    with pytest.raises(ValueError, match="mentre se n'està jugant una"):
        start_hand(new_game(seeded()), seeded())


def test_you_cannot_deal_once_the_game_is_over() -> None:
    state = _play_out_hand(new_game(seeded(5), target_score=1))
    assert state.phase is Phase.GAME_OVER
    with pytest.raises(ValueError, match="s'ha acabat"):
        start_hand(state, seeded())

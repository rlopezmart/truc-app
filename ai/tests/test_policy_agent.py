"""Proves de `PolicyAgent`."""

from random import Random

import pytest

from truc_ai.policy import default_params, heuristic_prior
from truc_ai.policy_agent import PolicyAgent
from truc_engine.deal import new_game, start_hand
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import GameState, Phase
from truc_engine.view import project_seat


def _states_of_a_whole_game(seed: int, target_score: int = 6) -> list[GameState]:
    rng = Random(seed)
    state = new_game(rng, target_score=target_score)
    seen = [state]
    while state.phase is not Phase.GAME_OVER:
        if state.phase is Phase.HAND_OVER:
            state = start_hand(state, rng)
        else:
            state = apply_action(state, rng.choice(legal_actions(state)))
        seen.append(state)
    return seen


def test_name_reflects_temperature() -> None:
    default = PolicyAgent(Random(0), params=default_params())
    assert default.name == "policy"
    warmer = PolicyAgent(Random(0), params=default_params(), temperature=2.5)
    assert "2.5" in warmer.name


@pytest.mark.parametrize("seed", range(10))
def test_always_returns_a_legal_action(seed: int) -> None:
    agent = PolicyAgent(Random(seed), params=heuristic_prior())
    for state in _states_of_a_whole_game(seed):
        if state.phase not in (Phase.PLAYING, Phase.TRUC_BETTING, Phase.ENVIT_BETTING):
            continue
        view = project_seat(state, state.to_act)
        action = agent.choose_action(view)
        assert action in view.legal_actions


def test_is_reproducible_given_the_same_seed() -> None:
    state = new_game(Random(1))
    view = project_seat(state, state.to_act)

    first = PolicyAgent(Random(42), params=heuristic_prior()).choose_action(view)
    second = PolicyAgent(Random(42), params=heuristic_prior()).choose_action(view)
    assert first == second


def test_raises_if_it_is_not_its_turn() -> None:
    state = new_game(Random(1))
    other_seat = 1 - state.to_act
    view = project_seat(state, other_seat)
    agent = PolicyAgent(Random(1), params=heuristic_prior())
    with pytest.raises(ValueError, match="torn"):
        agent.choose_action(view)

"""Proves de `policy.py`: categories, `PolicyParams` i la softmax."""

from pathlib import Path
from random import Random

import pytest

from truc_ai.features import NUM_FEATURES
from truc_ai.policy import (
    ACTION_CATEGORIES,
    PolicyParams,
    action_probabilities,
    category_of,
    default_params,
    heuristic_prior,
)
from truc_engine.actions import AcceptTruc, DeclineTruc, PlayCard, RaiseTruc
from truc_engine.betting import TrucLevel
from truc_engine.deal import new_game
from truc_engine.hierarchy import strength
from truc_engine.view import project_seat


def test_default_params_has_a_zero_row_per_category() -> None:
    params = default_params()
    assert set(params.weights) == set(ACTION_CATEGORIES)
    for row in params.weights.values():
        assert row == tuple(0.0 for _ in range(NUM_FEATURES))


def test_heuristic_prior_has_a_row_per_category() -> None:
    params = heuristic_prior()
    assert set(params.weights) == set(ACTION_CATEGORIES)
    for row in params.weights.values():
        assert len(row) == NUM_FEATURES


def test_play_categories_rank_by_current_strength_not_original() -> None:
    """`play_rank_0` és la més forta **entre les que queden**, no la posició
    original a la jerarquia: si ja s'ha jugat la millor, la que quedi passa
    a ser `play_rank_0`."""
    state = new_game(Random(1))
    seat = state.to_act
    view = project_seat(state, seat)
    by_strength = sorted(view.holding, key=strength)
    assert category_of(PlayCard(card=by_strength[0]), view) == "play_rank_0"
    assert category_of(PlayCard(card=by_strength[-1]), view) == f"play_rank_{len(by_strength) - 1}"


def test_truc_and_envit_actions_map_to_their_own_category() -> None:
    state = new_game(Random(2))
    view = project_seat(state, state.to_act)
    assert category_of(RaiseTruc(level=TrucLevel.TRUC), view) == "raise_truc_truc"
    assert category_of(AcceptTruc(), view) == "accept_truc"
    assert category_of(DeclineTruc(), view) == "decline_truc"


def test_action_probabilities_sum_to_one_and_cover_legal_actions() -> None:
    state = new_game(Random(3))
    view = project_seat(state, state.to_act)
    params = heuristic_prior()
    probabilities = action_probabilities(params, view)
    assert set(probabilities) == set(view.legal_actions)
    assert sum(probabilities.values()) == pytest.approx(1.0)
    assert all(p > 0 for p in probabilities.values())


def test_higher_temperature_moves_towards_uniform() -> None:
    state = new_game(Random(4))
    view = project_seat(state, state.to_act)
    params = heuristic_prior()

    cold = action_probabilities(params, view, temperature=0.1)
    hot = action_probabilities(params, view, temperature=100.0)

    uniform = 1 / len(view.legal_actions)
    cold_spread = max(cold.values()) - min(cold.values())
    hot_spread = max(hot.values()) - min(hot.values())
    assert hot_spread < cold_spread
    assert max(hot.values()) == pytest.approx(uniform, abs=0.05)


def test_zero_or_negative_temperature_is_rejected() -> None:
    state = new_game(Random(5))
    view = project_seat(state, state.to_act)
    with pytest.raises(ValueError, match="temperatura"):
        action_probabilities(heuristic_prior(), view, temperature=0.0)


def test_policy_params_round_trips_through_json() -> None:
    params = heuristic_prior()
    restored = PolicyParams.from_json(params.to_json())
    assert restored.weights == params.weights


def test_policy_params_saves_and_loads(tmp_path: Path) -> None:
    params = heuristic_prior()
    path = tmp_path / "policy.json"
    params.save(path)
    restored = PolicyParams.load(path)
    assert restored.weights == params.weights

"""Proves d'`extract_features`."""

from random import Random

import pytest

from truc_ai.features import FEATURE_NAMES, NUM_FEATURES, extract_features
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


def test_feature_names_and_values_have_the_same_length() -> None:
    assert len(FEATURE_NAMES) == NUM_FEATURES


def test_bias_is_always_one() -> None:
    view = project_seat(new_game(Random(1)), 0)
    features = extract_features(view)
    assert features[FEATURE_NAMES.index("bias")] == 1.0


@pytest.mark.parametrize("seed", range(10))
def test_extract_features_never_crashes_across_a_whole_game(seed: int) -> None:
    """Recorre partides senceres —incloent-hi cada mà després d'haver-ne
    jugat cartes— i comprova que sempre es poden extreure característiques
    per a qui té el torn, sense error."""
    for state in _states_of_a_whole_game(seed):
        if state.phase not in (Phase.PLAYING, Phase.TRUC_BETTING, Phase.ENVIT_BETTING):
            continue
        view = project_seat(state, state.to_act)
        features = extract_features(view)
        assert len(features) == NUM_FEATURES
        assert all(isinstance(value, float) for value in features)


def test_features_stay_within_expected_ranges() -> None:
    for state in _states_of_a_whole_game(2):
        if state.phase not in (Phase.PLAYING, Phase.TRUC_BETTING, Phase.ENVIT_BETTING):
            continue
        view = project_seat(state, state.to_act)
        values = dict(zip(FEATURE_NAMES, extract_features(view), strict=True))
        assert 0.0 <= values["envit_value"] <= 1.0
        assert 0.0 <= values["envit_win_probability"] <= 1.0
        assert 0.0 <= values["best_card_strength"] <= 1.0
        assert 0.0 <= values["second_card_strength"] <= 1.0
        assert 0.0 <= values["double_dummy_win_probability"] <= 1.0
        assert 0.0 <= values["unseen_stronger_cards"] <= 1.0
        assert -1.0 <= values["relative_score"] <= 1.0
        assert values["bias"] == 1.0

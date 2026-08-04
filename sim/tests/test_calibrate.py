"""Proves de `sim.calibrate`.

La prova ràpida només comprova que `calibrate()` corre i torna un
`PolicyParams` vàlid amb pocs recursos. La que demostra que val la pena
—que la política calibrada de debò bat `dummy` amb un marge real, no soroll
de repartiment— es marca `slow` perquè demana un lot prou gran per no ser
soroll.
"""

from pathlib import Path

import pytest

from truc_ai.catalog import AGENT_CATALOG
from truc_ai.policy import PolicyParams, default_params, heuristic_prior
from truc_sim.arena import run_match
from truc_sim.calibrate import calibrate


def test_calibrate_returns_a_full_set_of_weights() -> None:
    result = calibrate(iterations=2, games_per_evaluation=4, seed=1, target_score=4)
    assert set(result.params.weights) == set(heuristic_prior().weights)
    assert 0.0 <= result.win_rate <= 1.0
    assert result.iterations == 2


def test_calibrate_is_reproducible_given_the_same_seed() -> None:
    first = calibrate(iterations=3, games_per_evaluation=4, seed=7, target_score=4)
    second = calibrate(iterations=3, games_per_evaluation=4, seed=7, target_score=4)
    assert first.params.weights == second.params.weights
    assert first.win_rate == second.win_rate


def test_calibrate_accepts_a_custom_starting_point() -> None:
    result = calibrate(
        iterations=2, games_per_evaluation=4, seed=2, target_score=4, start=default_params()
    )
    assert set(result.params.weights) == set(default_params().weights)


def test_the_shipped_policy_d_file_is_valid_json() -> None:
    """`ai/src/truc_ai/data/policy_d.json` ha d'existir i carregar-se sense error:
    `python -m truc_ai.tables.build` no el genera, `truc_sim.calibrate` sí."""
    path = Path(__file__).parents[2] / "ai" / "src" / "truc_ai" / "data" / "policy_d.json"
    params = PolicyParams.load(path)
    assert set(params.weights) == set(heuristic_prior().weights)


@pytest.mark.slow
def test_the_shipped_policy_agent_beats_dummy_by_a_real_margin() -> None:
    """Regression: `policy` s'ha calibrat contra `dummy` i n'hi hauria de
    treure un marge real i estable, no només soroll de repartiment.

    El marge assolit (~60-65% sobre milers de partides) és molt més modest
    que el >80% que apuntava el pla original: la pujada de turó amb soroll
    gaussià que fa `sim.calibrate` és una cerca local senzilla, no el
    *fictitious play* complet d'ai/agent-approaches.md §3-D. És, amb tot, una
    millora real i validada fora de mostra (vegeu sim/README.md)."""
    assert "policy" in AGENT_CATALOG
    stats = run_match("policy", "dummy", games=1500, seed=123456, target_score=24)
    low = stats.win_rate - stats.win_rate_margin
    message = f"marge massa prim: {stats.win_rate:.3f} +/- {stats.win_rate_margin:.3f}"
    assert low > 0.55, message

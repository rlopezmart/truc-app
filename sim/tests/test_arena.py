"""Proves de `run_match`/`MatchStats`."""

import pytest

from truc_sim.arena import FROZEN_OPPONENTS, run_match


def test_dummy_against_dummy_lands_near_fifty_percent() -> None:
    """El primer senyal que els duplicats funcionen: dos agents idèntics han
    de quedar dins de l'interval del 50%."""
    stats = run_match("dummy", "dummy", games=300, seed=1, target_score=4)
    low, high = stats.win_rate - stats.win_rate_margin, stats.win_rate + stats.win_rate_margin
    assert low <= 0.5 <= high, f"50% no és dins de [{low:.3f}, {high:.3f}]"


def test_stats_are_reproducible_given_the_same_seed() -> None:
    first = run_match("dummy", "dummy", games=50, seed=7, target_score=4)
    second = run_match("dummy", "dummy", games=50, seed=7, target_score=4)
    assert first == second


def test_a_different_seed_is_not_forced_to_agree() -> None:
    """No és una prova d'igualtat estricta —dues llavors poden coincidir per
    atzar— però guarda que `seed` de debò s'utilitza."""
    first = run_match("dummy", "dummy", games=50, seed=1, target_score=4)
    second = run_match("dummy", "dummy", games=50, seed=2, target_score=4)
    assert first.wins != second.wins or first.losses != second.losses


def test_parallel_matches_serial_given_the_same_seed() -> None:
    serial = run_match("dummy", "dummy", games=40, seed=3, workers=1, target_score=4)
    parallel = run_match("dummy", "dummy", games=40, seed=3, workers=4, target_score=4)
    assert serial == parallel


def test_games_below_one_is_rejected() -> None:
    with pytest.raises(ValueError, match="1 repartiment"):
        run_match("dummy", "dummy", games=0, seed=1)


def test_wins_and_losses_add_up_to_twice_the_games() -> None:
    stats = run_match("dummy", "dummy", games=25, seed=4, target_score=4)
    assert stats.wins + stats.losses == 2 * stats.games


def test_the_frozen_opponent_pool_is_not_empty() -> None:
    assert FROZEN_OPPONENTS
    assert "dummy" in FROZEN_OPPONENTS

"""Proves de `sim.fictitious_play`."""

import random
from pathlib import Path

import pytest

from truc_ai.policy import ACTION_CATEGORIES, PolicyParams, default_params, heuristic_prior
from truc_sim.fictitious_play import (
    DUMMY_ELO,
    LeaderboardRow,
    Manifest,
    _isotropic_mutate,
    _update_step,
    elo_update,
    load_manifest,
    load_pool,
    promote,
    read_leaderboard,
    run,
    save_generation,
    save_manifest,
    win_rate_against,
    write_leaderboard_row,
)

# --------------------------------------------------------------------------
# Mutació i pas adaptatiu
# --------------------------------------------------------------------------


def test_isotropic_mutation_can_change_every_coordinate() -> None:
    """A diferència de `sim.calibrate._mutate` (3 coordenades), aquí totes hi poden canviar."""
    base = heuristic_prior()
    mutated = _isotropic_mutate(base, random.Random(1), step=1.0)
    changed = sum(
        1
        for category in ACTION_CATEGORIES
        for before, after in zip(base.weights[category], mutated.weights[category], strict=True)
        if before != after
    )
    total = sum(len(values) for values in base.weights.values())
    assert changed > total // 2, "la mutació isotròpica hauria de tocar la majoria dels pesos"


def test_zero_step_never_changes_anything() -> None:
    base = default_params()
    mutated = _isotropic_mutate(base, random.Random(1), step=0.0)
    assert mutated.weights == base.weights


def test_step_rule_of_fifths() -> None:
    assert _update_step(1.0, success_rate=0.5) > 1.0  # més d'1 de cada 5 -> puja
    assert _update_step(1.0, success_rate=0.0) < 1.0  # menys d'1 de cada 5 -> baixa
    assert _update_step(1.0, success_rate=0.2) == 1.0  # exactament al llindar -> es queda


# --------------------------------------------------------------------------
# Elo
# --------------------------------------------------------------------------


def test_elo_update_matched_opponents_50_percent_is_neutral() -> None:
    """Dos rivals igualats (mateix Elo) que es reparteixen les victòries a mitges no s'han
    de moure de lloc."""
    updated = elo_update(100.0, 100.0, score=0.5)
    assert updated == pytest.approx(100.0)


def test_elo_update_winning_against_a_stronger_opponent_raises_rating() -> None:
    updated = elo_update(0.0, 200.0, score=1.0)
    assert updated > 0.0


def test_elo_update_losing_against_a_weaker_opponent_lowers_rating() -> None:
    updated = elo_update(200.0, 0.0, score=0.0)
    assert updated < 200.0


def test_dummy_elo_is_the_fixed_anchor() -> None:
    assert DUMMY_ELO == 0.0


# --------------------------------------------------------------------------
# Persistència
# --------------------------------------------------------------------------


def test_save_and_load_a_generation_round_trips(tmp_path: Path) -> None:
    params = heuristic_prior()
    save_generation(tmp_path, 0, params)
    save_generation(tmp_path, 1, default_params())
    pool = load_pool(tmp_path)
    assert len(pool) == 2
    assert pool[0].weights == params.weights


def test_load_pool_is_empty_when_there_is_none(tmp_path: Path) -> None:
    assert load_pool(tmp_path) == []


def test_manifest_round_trips(tmp_path: Path) -> None:
    manifest = Manifest(
        seed=1, target_score=24, dummy_fraction=0.15, step=0.42, cumulative_games=100
    )
    path = tmp_path / "manifest.json"
    save_manifest(path, manifest)
    assert load_manifest(path) == manifest


def test_missing_manifest_is_none(tmp_path: Path) -> None:
    assert load_manifest(tmp_path / "nope.json") is None


def test_leaderboard_row_round_trips(tmp_path: Path) -> None:
    row = LeaderboardRow(
        generation=3,
        timestamp="2026-01-01T00:00:00+00:00",
        cumulative_games=42,
        step=0.31,
        win_rate_vs_dummy=0.6,
        win_rate_vs_heuristic_prior=0.55,
        win_rate_vs_prev_generation=0.5,
        elo=12.5,
    )
    path = tmp_path / "leaderboard.csv"
    write_leaderboard_row(path, row)
    rows = read_leaderboard(path)
    assert rows == [row]


def test_leaderboard_rows_append_in_order(tmp_path: Path) -> None:
    path = tmp_path / "leaderboard.csv"
    for generation in range(3):
        write_leaderboard_row(
            path,
            LeaderboardRow(
                generation=generation,
                timestamp="2026-01-01T00:00:00+00:00",
                cumulative_games=generation * 10,
                step=0.3,
                win_rate_vs_dummy=0.5,
                win_rate_vs_heuristic_prior=0.5,
                win_rate_vs_prev_generation=0.5,
                elo=float(generation),
            ),
        )
    rows = read_leaderboard(path)
    assert [row.generation for row in rows] == [0, 1, 2]


def test_missing_leaderboard_is_empty(tmp_path: Path) -> None:
    assert read_leaderboard(tmp_path / "nope.csv") == []


# --------------------------------------------------------------------------
# `run()`: fum, i sobretot represa
# --------------------------------------------------------------------------

_TINY_RUN_KWARGS = {
    "inner_iterations": 2,
    "games_per_evaluation": 2,
    "leaderboard_games": 2,
    "workers": 1,
    "target_score": 4,
    "seed": 1,
}


def test_run_produces_the_requested_generations(tmp_path: Path) -> None:
    run(tmp_path, generations=2, **_TINY_RUN_KWARGS)
    pool = load_pool(tmp_path)
    assert len(pool) == 3  # generació 0 (heuristic_prior) + 2
    rows = read_leaderboard(tmp_path / "leaderboard.csv")
    assert [row.generation for row in rows] == [0, 1, 2]


def test_run_resumes_instead_of_restarting(tmp_path: Path) -> None:
    """La prova que importa: cridar `run()` dues vegades sobre el mateix directori hi suma
    generacions, no en torna a fer 3 de zero ni en fa 3+3=6 sense adonar-se'n."""
    run(tmp_path, generations=2, **_TINY_RUN_KWARGS)
    run(tmp_path, generations=4, **_TINY_RUN_KWARGS)

    pool = load_pool(tmp_path)
    assert len(pool) == 5  # generació 0 + 4, ni 3 ni 9

    rows = read_leaderboard(tmp_path / "leaderboard.csv")
    assert [row.generation for row in rows] == [0, 1, 2, 3, 4]

    # Les tres primeres generacions no s'han recalculat en represa: mateixa marca horària.
    first_pass_rows = {row.generation: row.timestamp for row in rows[:3]}
    run(tmp_path, generations=4, **_TINY_RUN_KWARGS)
    rows_again = read_leaderboard(tmp_path / "leaderboard.csv")
    assert len(rows_again) == 5
    for row in rows_again[:3]:
        assert row.timestamp == first_pass_rows[row.generation]


def test_run_with_nothing_new_to_do_is_a_no_op(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run(tmp_path, generations=2, **_TINY_RUN_KWARGS)
    pool_before = load_pool(tmp_path)
    run(tmp_path, generations=1, **_TINY_RUN_KWARGS)
    pool_after = load_pool(tmp_path)
    assert len(pool_before) == len(pool_after) == 3
    assert "res a fer" in capsys.readouterr().out


# --------------------------------------------------------------------------
# `promote`
# --------------------------------------------------------------------------


def test_promote_picks_the_highest_elo_entry(tmp_path: Path) -> None:
    run(tmp_path, generations=3, **_TINY_RUN_KWARGS)
    rows = read_leaderboard(tmp_path / "leaderboard.csv")
    best = max(rows, key=lambda row: row.elo)

    out_path = tmp_path / "promoted.json"
    promote(tmp_path, out_path)

    pool = load_pool(tmp_path)
    promoted = PolicyParams.load(out_path)
    assert promoted.weights == pool[best.generation].weights


def test_promote_accepts_an_explicit_generation(tmp_path: Path) -> None:
    run(tmp_path, generations=2, **_TINY_RUN_KWARGS)
    out_path = tmp_path / "promoted.json"
    promote(tmp_path, out_path, generation=0)
    promoted = PolicyParams.load(out_path)
    assert promoted.weights == heuristic_prior().weights


def test_promote_without_a_pool_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="piscina"):
        promote(tmp_path, tmp_path / "out.json")


# --------------------------------------------------------------------------
# `win_rate_against`: fum amb `workers > 1`
# --------------------------------------------------------------------------


@pytest.mark.slow
def test_win_rate_against_matches_serial_and_parallel() -> None:
    params = heuristic_prior()
    serial = win_rate_against(params, "dummy", games=20, seed=1, target_score=6, workers=1)
    parallel = win_rate_against(params, "dummy", games=20, seed=1, target_score=6, workers=2)
    assert serial == parallel

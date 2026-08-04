"""Proves de la taula d'equitat d'envits (ai/agent-approaches.md §1.3).

Les proves ràpides llegeixen el fitxer de dades ja versionat
(`ai/src/truc_ai/data/envit_equity.json`) contra valors de referència
publicats al document de disseny. La que torna a calcular la taula sencera
des de zero —la que de debò posa a prova l'algorisme, no només el fitxer— es
marca `slow`.
"""

import pytest

from truc_ai.tables.envit_equity import (
    compute_envit_equity_table,
    envit_value_frequency,
    envit_win_probability,
    value_frequencies,
)

# Valors de referència d'ai/agent-approaches.md §1.3 (arrodonits a 3 decimals
# al document; aquí es comprova amb una tolerància que ho absorbeix).
_REFERENCE = {
    20: (0.029, 0.358, 0.337),
    24: (0.052, 0.481, 0.432),
    26: (0.052, 0.589, 0.540),
    27: (0.075, 0.672, 0.597),
    29: (0.040, 0.766, 0.726),
    31: (0.054, 0.872, 0.818),
    33: (0.047, 0.963, 0.923),
    35: (0.022, 1.000, 1.000),
}


def test_there_are_22_distinct_envit_values() -> None:
    frequencies = value_frequencies()
    assert len(frequencies) == 22


def test_value_frequencies_sum_to_one() -> None:
    assert sum(value_frequencies().values()) == pytest.approx(1.0)


def test_the_non_matching_bucket_matches_the_document() -> None:
    """0,343 combinats: 0, 1, 3, 4, 5, 6 i 7 (mai 2: cap carta hi val 2)."""
    non_matching = (0, 1, 3, 4, 5, 6, 7)
    frequencies = value_frequencies()
    assert set(frequencies) & set(range(8)) == set(non_matching)
    assert sum(frequencies[v] for v in non_matching) == pytest.approx(0.343, abs=1e-3)


@pytest.mark.parametrize("value", sorted(_REFERENCE))
def test_matched_values_match_the_reference_table(value: int) -> None:
    freq, as_leader, otherwise = _REFERENCE[value]
    assert envit_value_frequency(value) == pytest.approx(freq, abs=1e-3)
    assert envit_win_probability(value, as_hand_leader=True) == pytest.approx(as_leader, abs=1e-3)
    assert envit_win_probability(value, as_hand_leader=False) == pytest.approx(otherwise, abs=1e-3)


def test_being_the_hand_leader_never_hurts() -> None:
    """Ser mà guanya els empats: mai pot valer menys que no ser-ho."""
    for value in value_frequencies():
        as_leader = envit_win_probability(value, as_hand_leader=True)
        otherwise = envit_win_probability(value, as_hand_leader=False)
        assert as_leader >= otherwise


def test_win_probability_is_non_decreasing_in_value() -> None:
    values = sorted(value_frequencies())
    for as_leader in (True, False):
        probs = [envit_win_probability(v, as_hand_leader=as_leader) for v in values]
        assert probs == sorted(probs)


def test_the_maximum_value_always_wins() -> None:
    assert envit_win_probability(35, as_hand_leader=True) == pytest.approx(1.0)
    assert envit_win_probability(35, as_hand_leader=False) == pytest.approx(1.0)


def test_an_unknown_value_raises() -> None:
    with pytest.raises(KeyError):
        envit_win_probability(2, as_hand_leader=True)


@pytest.mark.slow
def test_recomputing_from_scratch_matches_the_checked_in_data() -> None:
    """La prova que de debò posa a prova l'algorisme, no el fitxer ja generat."""
    fresh = compute_envit_equity_table()
    for value in _REFERENCE:
        as_leader, otherwise = fresh[value]
        assert as_leader == pytest.approx(
            envit_win_probability(value, as_hand_leader=True), abs=1e-9
        )
        assert otherwise == pytest.approx(
            envit_win_probability(value, as_hand_leader=False), abs=1e-9
        )

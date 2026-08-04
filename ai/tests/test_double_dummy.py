"""Proves de la taula de doble mort (ai/agent-approaches.md §1.2c).

La prova que de debò importa és `test_conformance_against_the_real_engine`:
recorre `engine.apply_action()`/`legal_actions()` de veritat sobre repartiments
reals (cartes concretes, no triples de força abstrets) per validar
`double_dummy_winner()` de manera independent de com s'ha construït. La resta
de proves llegeixen el fitxer de dades ja versionat.
"""

import random

import pytest

from truc_ai.tables.double_dummy import (
    CANONICAL_TRIPLES,
    Triple,
    compute_double_dummy_table,
    double_dummy_winner,
)
from truc_engine.actions import PlayCard
from truc_engine.cards import DECK
from truc_engine.hierarchy import strength
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import DEFAULT_TARGET_SCORE, GameState, Phase, Seat


def _reference_winner(
    mine: tuple[object, ...], theirs: tuple[object, ...], hand_leader: Seat
) -> bool:
    """Minimax de debò, cridant `engine.apply_action()` sobre `PlayCard` únicament.

    Cap aposta pel mig a posta: el doble mort és el subjoc de només cartes,
    sense truc ni envits (ai/agent-approaches.md §1.2c). `state.holdings[0]`
    és sempre «mine»: qui guanya el truc es llegeix a `state.truc_winner`.
    """
    state = GameState(
        target_score=DEFAULT_TARGET_SCORE,
        scores=(0, 0),
        hand_number=1,
        hand_leader=hand_leader,
        leader=hand_leader,
        to_act=hand_leader,
        holdings=(mine, theirs),  # type: ignore[arg-type]
        dealt=(mine, theirs),  # type: ignore[arg-type]
        current_trick=(),
        tricks=(),
        phase=Phase.PLAYING,
    )

    def solve(state: GameState) -> bool:
        if state.phase in (Phase.HAND_OVER, Phase.GAME_OVER):
            return state.truc_winner == 0
        actions = [a for a in legal_actions(state) if isinstance(a, PlayCard)]
        outcomes = [solve(apply_action(state, a)) for a in actions]
        return max(outcomes) if state.to_act == 0 else min(outcomes)

    return solve(state)


def test_there_are_588_canonical_strength_triples() -> None:
    assert len(CANONICAL_TRIPLES) == 588


def test_triples_are_sorted_ascending() -> None:
    for triple in CANONICAL_TRIPLES:
        assert list(triple) == sorted(triple)


def test_unsorted_input_is_canonicalised() -> None:
    ordered: Triple = (3, 7, 1)
    canonical: Triple = (1, 3, 7)
    assert double_dummy_winner(ordered, canonical, mine_is_hand_leader=True) == double_dummy_winner(
        canonical, canonical, mine_is_hand_leader=True
    )


def test_conformance_against_the_real_engine() -> None:
    """Cada resultat abstret ha de coincidir amb un minimax de debò sobre `engine`.

    Cal jugar amb cartes reals, no triples: dues cartes diferents amb la
    mateixa força han de portar exactament al mateix resultat, i això només
    es pot comprovar cridant `engine` sobre mans de veritat.
    """
    rng = random.Random(2)
    for _ in range(60):
        deck = list(DECK)
        rng.shuffle(deck)
        mine_cards = tuple(deck[:3])
        their_cards = tuple(deck[3:6])
        hand_leader = rng.choice((0, 1))

        expected = _reference_winner(mine_cards, their_cards, hand_leader)
        a, b, c = sorted(strength(card) for card in mine_cards)
        mine_triple: Triple = (a, b, c)
        d, e, f = sorted(strength(card) for card in their_cards)
        their_triple: Triple = (d, e, f)
        got = double_dummy_winner(mine_triple, their_triple, mine_is_hand_leader=(hand_leader == 0))
        assert got == expected, (mine_cards, their_cards, hand_leader)


def test_swapping_sides_and_leader_negates_the_result() -> None:
    """Simetria: si `mine` guanya essent mà, `theirs` perd essent-ho ell contra `mine`."""
    rng = random.Random(3)
    for _ in range(200):
        mine = rng.choice(CANONICAL_TRIPLES)
        theirs = rng.choice(CANONICAL_TRIPLES)
        as_leader = rng.choice((True, False))
        forward = double_dummy_winner(mine, theirs, mine_is_hand_leader=as_leader)
        backward = double_dummy_winner(theirs, mine, mine_is_hand_leader=not as_leader)
        assert forward == (not backward)


def test_a_strictly_stronger_triple_beats_a_strictly_weaker_one() -> None:
    """`(1, 2, 3)` (les tres cartes més fortes possibles) mai pot perdre."""
    strongest = (1, 2, 3)
    weakest = (13, 14, 15)
    assert double_dummy_winner(strongest, weakest, mine_is_hand_leader=False)
    assert double_dummy_winner(strongest, weakest, mine_is_hand_leader=True)


@pytest.mark.slow
def test_recomputing_from_scratch_is_globally_balanced() -> None:
    """Cada partida té un guanyador: la meitat exacta de les 588x588x2 entrades guanyen."""
    table = compute_double_dummy_table()
    assert len(table) == 588 * 588 * 2
    assert sum(table.values()) == len(table) // 2


@pytest.mark.slow
def test_the_hand_leader_wins_about_45_percent_of_the_time() -> None:
    """Regression contra ai/agent-approaches.md §1.2e: 45,4% sobre repartiments reals."""
    rng = random.Random(4)
    wins = 0
    samples = 20_000
    for _ in range(samples):
        deck = list(range(len(DECK)))
        rng.shuffle(deck)
        a, b, c = (strength(DECK[i]) for i in deck[:3])
        mine: Triple = (a, b, c)
        d, e, f = (strength(DECK[i]) for i in deck[3:6])
        theirs: Triple = (d, e, f)
        if double_dummy_winner(mine, theirs, mine_is_hand_leader=True):
            wins += 1
    rate = wins / samples
    assert rate == pytest.approx(0.454, abs=0.01)

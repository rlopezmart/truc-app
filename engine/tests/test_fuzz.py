"""Partides senceres jugades a l'atzar, per trobar el que les proves triades no veuen.

No hi ha cap agent aquí: es tria uniformement d'entre `legal_actions()`. Serveix
per comprovar que el motor no s'encalla, no arriba mai a un estat impossible i
tanca sempre les partides. Amb llavor fixa, de manera que un error es pugui
reproduir exactament.
"""

from random import Random

import pytest
from engine.tests.conftest import seeded

from truc_engine.actions import RaiseTruc
from truc_engine.deal import new_game, start_hand
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import (
    CARDS_PER_HAND,
    NUM_SEATS,
    TRICKS_PER_HAND,
    GameState,
    Phase,
)

_MAX_HANDS = 2000
"""Fre de seguretat: si una partida a 12 punts passa d'aquí, no acaba mai."""


def _check_invariants(state: GameState, previous: GameState | None) -> None:
    """El que ha de ser cert de qualsevol estat que el motor produeixi.

    `previous` és l'estat immediatament anterior de la mateixa mà, o `None`
    si no n'hi ha (primer pas, o s'acaba de repartir una mà nova).
    """
    assert set(state.holdings[0]) & set(state.holdings[1]) == set()
    assert len(state.current_trick) < NUM_SEATS
    assert len(state.tricks) <= TRICKS_PER_HAND
    assert state.to_act in range(NUM_SEATS)
    assert state.leader in range(NUM_SEATS)
    assert state.hand_leader in range(NUM_SEATS)
    assert all(points >= 0 for points in state.scores)

    # Ningú no pot tenir més cartes de les que li han repartit, i entre les que
    # queden a la mà i les que hi ha damunt la taula no se'n pot perdre cap.
    for seat in range(NUM_SEATS):
        on_table = sum(
            1 for trick in state.tricks for played in trick.played if played.seat == seat
        )
        on_table += sum(1 for played in state.current_trick if played.seat == seat)
        assert len(state.holdings[seat]) + on_table == CARDS_PER_HAND

    # `pending_truc` i `truc_opener` van sempre junts, tinguem la fase que
    # tinguem: durant l'excepció d'envidar abans de respondre un truc
    # pendent, aquest queda a l'espera amb `Phase.ENVIT_BETTING` en curs.
    assert (state.pending_truc is not None) == (state.truc_opener is not None)
    if state.phase is Phase.TRUC_BETTING:
        assert state.pending_truc is not None

    # La fase i la pujada d'envit pendent van sempre juntes.
    assert (state.phase is Phase.ENVIT_BETTING) == (state.pending_envit is not None)
    if state.pending_envit is not None:
        assert state.envit_opener is not None

    # Bloqueig d'alternança: si qui té el torn ha pujat l'últim, pujar no és
    # una opció legal fins que l'altre ho faci.
    if state.phase is Phase.PLAYING and state.last_truc_raiser == state.to_act:
        assert not any(isinstance(action, RaiseTruc) for action in legal_actions(state))

    # Els punts d'envits només s'atorguen en tancar la mà, mai abans.
    if state.envit_points is not None:
        assert state.phase in (Phase.HAND_OVER, Phase.GAME_OVER)

    # Un cop obert dins d'una mà, `envit_opener` no canvia mai: la ronda
    # d'envits és definitiva (game-rules.md: «cap jugador torna a tenir
    # paraula»).
    if previous is not None and previous.envit_opener is not None:
        assert state.envit_opener == previous.envit_opener


def _play_random_game(rng: Random, target_score: int) -> GameState:
    state = new_game(rng, target_score=target_score, first_leader=rng.randrange(NUM_SEATS))
    hands = 0
    while state.phase is not Phase.GAME_OVER:
        if state.phase is Phase.HAND_OVER:
            state = start_hand(state, rng)
            hands += 1
            assert hands < _MAX_HANDS, "la partida no s'acaba mai"
            continue

        actions = legal_actions(state)
        assert actions, "hi ha una fase PLAYING sense cap acció legal"
        previous = state
        state = apply_action(state, rng.choice(actions))
        _check_invariants(state, previous)
    return state


@pytest.mark.parametrize("seed", range(50))
def test_random_games_always_terminate_and_stay_consistent(seed: int) -> None:
    final = _play_random_game(seeded(seed), target_score=6)

    assert final.phase is Phase.GAME_OVER
    assert final.game_winner is not None
    assert final.scores[final.game_winner] >= final.target_score
    # Només la mà que decideix la partida pot fer pujar els punts per damunt de
    # l'objectiu, i només els de qui la guanya: el perdedor es queda amb el que
    # tenia abans, que ja havia de ser inferior o la partida ja hauria acabat.
    assert final.scores[1 - final.game_winner] < final.target_score


@pytest.mark.parametrize("seed", range(20))
def test_a_hand_never_needs_more_than_three_tricks(seed: int) -> None:
    rng = seeded(seed)
    state = new_game(rng, target_score=6)
    while state.phase is not Phase.GAME_OVER:
        if state.phase is Phase.HAND_OVER:
            assert len(state.tricks) <= TRICKS_PER_HAND
            assert state.truc_winner is not None
            state = start_hand(state, rng)
            continue
        state = apply_action(state, rng.choice(legal_actions(state)))


@pytest.mark.slow
@pytest.mark.parametrize("target_score", [12, 24])
def test_many_full_length_games(target_score: int) -> None:
    """Mil partides a la puntuació de debò. Només a la CI completa."""
    for seed in range(1000):
        final = _play_random_game(seeded(seed), target_score=target_score)
        assert final.game_winner is not None
        # Amb l'escala del truc la mà guanyadora pot pujar de llarg
        # l'objectiu (un val tot val la puntuació sencera per si sol).
        assert max(final.scores) >= target_score


def test_states_survive_a_round_trip_through_validation() -> None:
    """Cap transició no ha d'introduir camps que `GameState` no reconegui."""
    rng = seeded(99)
    state = new_game(rng, target_score=3)
    while state.phase is not Phase.GAME_OVER:
        if state.phase is Phase.HAND_OVER:
            state = start_hand(state, rng)
            continue
        state = apply_action(state, rng.choice(legal_actions(state)))
        assert GameState.model_validate(state.model_dump()) == state

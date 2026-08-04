"""Prova de conformitat: `fasthand` ha de coincidir amb `engine`, sempre.

`ai.fasthand` és una traducció manual de `engine.rules` a Python pla per
anar més ràpid. Cap prova que miri només `fasthand` pot detectar que la
traducció s'ha equivocat: cal recórrer els dos arbres **en paral·lel**,
sobre la mateixa seqüència d'accions, i comparar-los a cada node — invariant
1 de `CLAUDE.md`: `engine` continua sent la font de veritat.
"""

import random

import pytest

from truc_ai import fasthand
from truc_engine.actions import (
    AcceptEnvit,
    AcceptTruc,
    Action,
    DeclineEnvit,
    DeclineTruc,
    PlayCard,
    RaiseEnvit,
    RaiseTruc,
)
from truc_engine.cards import DECK
from truc_engine.rules import apply_action, legal_actions
from truc_engine.state import GameState, Phase, Seat


def _translate(action: Action) -> fasthand.Action:
    """L'equivalent en `fasthand` d'una acció real d'`engine`."""
    match action:
        case PlayCard(card=card):
            return ("play", fasthand.card_index(card))
        case RaiseTruc(level=level):
            return ("raise_truc", level)
        case AcceptTruc():
            return ("accept_truc",)
        case DeclineTruc():
            return ("decline_truc",)
        case RaiseEnvit(level=level):
            return ("raise_envit", level)
        case AcceptEnvit():
            return ("accept_envit",)
        case DeclineEnvit():  # pragma: no branch - unió exhaustiva
            return ("decline_envit",)


def _translated_holdings(state: GameState) -> tuple[tuple[int, ...], tuple[int, ...]]:
    return (
        tuple(fasthand.card_index(c) for c in state.holdings[0]),
        tuple(fasthand.card_index(c) for c in state.holdings[1]),
    )


def _translated_deal(state: GameState) -> tuple[fasthand.CardTriple, fasthand.CardTriple]:
    """Les 3 cartes repartides a cada seient, per a `fasthand.new_hand()`."""
    a, b, c = (fasthand.card_index(card) for card in state.dealt[0])
    d, e, f = (fasthand.card_index(card) for card in state.dealt[1])
    return ((a, b, c), (d, e, f))


def _assert_states_agree(state: GameState, fast: fasthand.HandState) -> None:
    assert state.to_act == fast.to_act
    # `fasthand` no coneix `Phase.GAME_OVER`: només gestiona una mà, no la
    # partida sencera, així que una mà que decideix la partida hi queda com
    # a `HAND_OVER` igualment (`fast.game_winner` és qui ho diu).
    if state.phase is Phase.GAME_OVER:
        assert fast.phase is Phase.HAND_OVER
    else:
        assert state.phase == fast.phase
    assert state.truc_level == fast.truc_level
    assert state.pending_truc == fast.pending_truc
    assert state.last_truc_raiser == fast.last_truc_raiser
    assert state.envit_level == fast.envit_level
    assert state.pending_envit == fast.pending_envit
    assert state.envit_opener == fast.envit_opener
    assert state.envit_declined_by == fast.envit_declined_by
    assert _translated_holdings(state) == fast.holdings
    assert tuple((p.seat, fasthand.card_index(p.card)) for p in state.current_trick) == (
        fast.current_trick
    )
    assert tuple(t.winner for t in state.tricks) == fast.trick_results


def _new_real_hand(
    rng: random.Random, *, target_score: int, scores: tuple[int, int], hand_leader: Seat
) -> GameState:
    """Una mà nova amb un marcador arbitrari (no només `(0, 0)`, per posar a
    prova `la falta`/`val tot` i el tancament immediat de la partida)."""
    deck = list(DECK)
    rng.shuffle(deck)
    holdings = (tuple(deck[:3]), tuple(deck[3:6]))
    return GameState(
        target_score=target_score,
        scores=scores,
        hand_number=1,
        hand_leader=hand_leader,
        leader=hand_leader,
        to_act=hand_leader,
        holdings=holdings,
        dealt=holdings,
        current_trick=(),
        tricks=(),
        phase=Phase.PLAYING,
    )


def _walk_one_hand(rng: random.Random, *, target_score: int, scores: tuple[int, int]) -> None:
    hand_leader = rng.choice((0, 1))
    state = _new_real_hand(rng, target_score=target_score, scores=scores, hand_leader=hand_leader)
    fast = fasthand.new_hand(
        target_score=target_score,
        scores=scores,
        hand_leader=hand_leader,
        holdings=_translated_deal(state),
    )
    _assert_states_agree(state, fast)

    while state.phase not in (Phase.HAND_OVER, Phase.GAME_OVER):
        real_actions = legal_actions(state)
        fast_actions = fasthand.legal_actions(fast)
        translated = {_translate(a) for a in real_actions}
        assert translated == set(fast_actions), (state.phase, translated, fast_actions)

        chosen = rng.choice(real_actions)
        state = apply_action(state, chosen)
        fast = fasthand.apply_action(fast, _translate(chosen))
        _assert_states_agree(state, fast)

    assert state.truc_winner == fast.truc_winner
    assert state.truc_points == fast.truc_points
    assert state.envit_winner == fast.envit_winner
    assert state.envit_points == fast.envit_points
    assert (state.game_winner is not None) == (fast.game_winner is not None)
    if state.game_winner is not None:
        assert state.game_winner == fast.game_winner


# Marcadors escollits per forçar `la falta` petita, `val tot` i el tancament
# immediat de la partida pels envits abans que el truc arribi a pagar-se.
_SCORE_SCENARIOS = (
    (24, (0, 0)),
    (24, (20, 18)),
    (24, (23, 0)),
    (4, (0, 0)),
    (4, (3, 2)),
    (1, (0, 0)),
)


@pytest.mark.parametrize(("target_score", "scores"), _SCORE_SCENARIOS)
def test_fasthand_matches_engine_hand_by_hand(target_score: int, scores: tuple[int, int]) -> None:
    rng = random.Random(hash((target_score, scores)) & 0xFFFF)
    for _ in range(20):
        _walk_one_hand(rng, target_score=target_score, scores=scores)


@pytest.mark.slow
@pytest.mark.parametrize(("target_score", "scores"), _SCORE_SCENARIOS)
def test_fasthand_matches_engine_over_many_hands(
    target_score: int, scores: tuple[int, int]
) -> None:
    rng = random.Random(hash((target_score, scores, "slow")) & 0xFFFF)
    for _ in range(500):
        _walk_one_hand(rng, target_score=target_score, scores=scores)

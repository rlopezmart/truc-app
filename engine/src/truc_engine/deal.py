"""Començar una partida i repartir les mans.

L'invariant 1 de `CLAUDE.md` diu que `engine` no genera aleatorietat pel seu
compte: el generador s'injecta sempre des de fora. Per això aquestes funcions
reben un `random.Random` i el mòdul no importa mai `random` a seques.

Repartir és l'única cosa no determinista del joc, i per això viu aquí i no a
`apply_action()`: aplicar una acció és sempre determinista.
"""

from random import Random

from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import DECK, Card
from truc_engine.state import (
    CARDS_PER_HAND,
    DEFAULT_TARGET_SCORE,
    NUM_SEATS,
    GameState,
    Phase,
    Seat,
    opponent,
)


def _deal_holdings(rng: Random) -> tuple[tuple[Card, ...], tuple[Card, ...]]:
    """Mescla la baralla i en reparteix 3 cartes a cada seient."""
    deck = list(DECK)
    rng.shuffle(deck)
    return (
        tuple(deck[:CARDS_PER_HAND]),
        tuple(deck[CARDS_PER_HAND : CARDS_PER_HAND * NUM_SEATS]),
    )


def new_game(
    rng: Random,
    *,
    target_score: int = DEFAULT_TARGET_SCORE,
    first_leader: Seat = 0,
) -> GameState:
    """Una partida nova amb la primera mà ja repartida.

    `first_leader` és qui comença la primera bassa de la primera mà; després va
    rotant a cada mà.
    """
    if target_score < 1:
        msg = f"La puntuació objectiu ha de ser com a mínim 1, i és {target_score}."
        raise ValueError(msg)
    if first_leader not in range(NUM_SEATS):
        msg = f"El seient {first_leader} no existeix en una taula de {NUM_SEATS}."
        raise ValueError(msg)

    holdings = _deal_holdings(rng)
    return GameState(
        target_score=target_score,
        scores=(0, 0),
        hand_number=1,
        hand_leader=first_leader,
        leader=first_leader,
        to_act=first_leader,
        holdings=holdings,
        dealt=holdings,
        current_trick=(),
        tricks=(),
        phase=Phase.PLAYING,
    )


def start_hand(state: GameState, rng: Random) -> GameState:
    """Reparteix la mà següent a partir d'un estat amb la mà acabada.

    Qui comença la primera bassa va rotant, tal com diu «Dinàmica del joc» a
    docs/game-rules.md.
    """
    if state.phase is Phase.PLAYING:
        msg = "No es pot repartir una mà nova mentre se n'està jugant una."
        raise ValueError(msg)
    if state.phase is Phase.GAME_OVER:
        msg = "La partida s'ha acabat: no s'hi reparteixen més mans."
        raise ValueError(msg)

    leader = opponent(state.hand_leader)
    holdings = _deal_holdings(rng)
    return state.model_copy(
        update={
            "hand_number": state.hand_number + 1,
            "hand_leader": leader,
            "leader": leader,
            "to_act": leader,
            "holdings": holdings,
            "dealt": holdings,
            "current_trick": (),
            "tricks": (),
            "phase": Phase.PLAYING,
            "truc_winner": None,
            "truc_level": TrucLevel.NONE,
            "pending_truc": None,
            "truc_opener": None,
            "last_truc_raiser": None,
            "truc_points": None,
            "envit_level": EnvitLevel.NONE,
            "pending_envit": None,
            "envit_opener": None,
            "envit_declined_by": None,
            "envit_winner": None,
            "envit_points": None,
            "envit_showdown": None,
        }
    )

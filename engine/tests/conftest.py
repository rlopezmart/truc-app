"""Ajudes compartides per les proves del motor."""

from random import Random

from truc_engine.betting import TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.state import DEFAULT_TARGET_SCORE, GameState, Phase, Seat


def card(rank: Rank, suit: Suit) -> Card:
    """Drecera per escriure cartes sense soroll."""
    return Card(rank=rank, suit=suit)


def make_state(
    *,
    holdings: tuple[tuple[Card, ...], tuple[Card, ...]],
    hand_leader: Seat = 0,
    leader: Seat | None = None,
    to_act: Seat | None = None,
    scores: tuple[int, int] = (0, 0),
    target_score: int = DEFAULT_TARGET_SCORE,
    phase: Phase = Phase.PLAYING,
    truc_level: TrucLevel = TrucLevel.NONE,
    pending_truc: TrucLevel | None = None,
    truc_opener: Seat | None = None,
    last_truc_raiser: Seat | None = None,
) -> GameState:
    """Un estat al començament d'una mà, amb les cartes que digui la prova.

    Permet muntar situacions concretes sense dependre de cap llavor. Per
    defecte comença i juga el seient de `hand_leader`, sense cap aposta en
    joc. Els paràmetres d'aposta permeten muntar una `Phase.TRUC_BETTING` a
    punt de respondre, o una `Phase.PLAYING` amb un `truc_level` ja acceptat.
    """
    effective_leader = hand_leader if leader is None else leader
    return GameState(
        target_score=target_score,
        scores=scores,
        hand_number=1,
        hand_leader=hand_leader,
        leader=effective_leader,
        to_act=effective_leader if to_act is None else to_act,
        holdings=holdings,
        current_trick=(),
        tricks=(),
        phase=phase,
        truc_level=truc_level,
        pending_truc=pending_truc,
        truc_opener=truc_opener,
        last_truc_raiser=last_truc_raiser,
    )


def seeded(seed: int = 0) -> Random:
    """Un generador amb llavor fixa, perquè les proves siguin reproduïbles."""
    return Random(seed)

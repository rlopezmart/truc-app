"""Ajudes compartides per les proves del motor."""

from random import Random

from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.state import DEFAULT_TARGET_SCORE, EnvitShowdown, GameState, Phase, Seat


def card(rank: Rank, suit: Suit) -> Card:
    """Drecera per escriure cartes sense soroll."""
    return Card(rank=rank, suit=suit)


def make_state(
    *,
    holdings: tuple[tuple[Card, ...], tuple[Card, ...]],
    dealt: tuple[tuple[Card, ...], tuple[Card, ...]] | None = None,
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
    envit_level: EnvitLevel = EnvitLevel.NONE,
    pending_envit: EnvitLevel | None = None,
    envit_opener: Seat | None = None,
    envit_declined_by: Seat | None = None,
    envit_winner: Seat | None = None,
    envit_points: int | None = None,
    envit_showdown: EnvitShowdown | None = None,
) -> GameState:
    """Un estat al començament d'una mà, amb les cartes que digui la prova.

    Permet muntar situacions concretes sense dependre de cap llavor. Per
    defecte comença i juga el seient de `hand_leader`, sense cap aposta en
    joc. Els paràmetres d'aposta permeten muntar una `Phase.TRUC_BETTING` o
    `Phase.ENVIT_BETTING` a punt de respondre, o una `Phase.PLAYING` amb un
    graó ja acceptat. `dealt` per defecte és `holdings`: n'hi ha prou per a
    la immensa majoria de proves, on ningú ha jugat cap carta encara.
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
        dealt=holdings if dealt is None else dealt,
        current_trick=(),
        tricks=(),
        phase=phase,
        truc_level=truc_level,
        pending_truc=pending_truc,
        truc_opener=truc_opener,
        last_truc_raiser=last_truc_raiser,
        envit_level=envit_level,
        pending_envit=pending_envit,
        envit_opener=envit_opener,
        envit_declined_by=envit_declined_by,
        envit_winner=envit_winner,
        envit_points=envit_points,
        envit_showdown=envit_showdown,
    )


def seeded(seed: int = 0) -> Random:
    """Un generador amb llavor fixa, perquè les proves siguin reproduïbles."""
    return Random(seed)

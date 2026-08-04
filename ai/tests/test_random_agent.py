"""Proves de `RandomAgent`.

Fa servir una vista falsa mínima, definida aquí mateix: `ai/tests` tampoc no
importa `truc_referee` (invariant 2 de `CLAUDE.md`).
"""

from dataclasses import dataclass, field
from random import Random

import pytest

from truc_ai.random_agent import RandomAgent
from truc_engine.actions import AcceptTruc, Action, DeclineTruc, PlayCard, RaiseTruc
from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.envit import EnvitPair
from truc_engine.state import EnvitShowdown, Phase, PlayedCard, Seat, Trick

_ONZE_BASTOS = Card(rank=Rank.ONZE, suit=Suit.BASTOS)
_TRES_COPES = Card(rank=Rank.TRES, suit=Suit.COPES)
_QUATRE_ESPASES = Card(rank=Rank.QUATRE, suit=Suit.ESPASES)


@dataclass
class _FakeView:
    """Compleix `AgentView` per estructura, sense dependre de `truc_referee`."""

    legal_actions: tuple[Action, ...]
    seat: Seat = 0
    holding: tuple[Card, ...] = ()
    opponent_card_count: int = 3
    current_trick: tuple[PlayedCard, ...] = ()
    tricks: tuple[Trick, ...] = field(default_factory=tuple)
    scores: tuple[int, int] = (0, 0)
    target_score: int = 24
    hand_number: int = 1
    hand_leader: Seat = 0
    leader: Seat = 0
    to_act: Seat = 0
    phase: Phase = Phase.PLAYING
    truc_level: TrucLevel = TrucLevel.NONE
    pending_truc: TrucLevel | None = None
    truc_value: int = 1
    pending_truc_value: int | None = None
    envit_level: EnvitLevel = EnvitLevel.NONE
    pending_envit: EnvitLevel | None = None
    envit_value: int = 0
    pending_envit_value: int | None = None
    envit_opener: Seat | None = None
    envit_declined_by: Seat | None = None
    last_truc_raiser: Seat | None = None
    your_envit: EnvitPair = field(
        default_factory=lambda: EnvitPair(cards=(_ONZE_BASTOS, _TRES_COPES), value=8)
    )
    your_turn: bool = True
    truc_winner: Seat | None = None
    truc_points: int | None = None
    envit_winner: Seat | None = None
    envit_points: int | None = None
    envit_showdown: EnvitShowdown | None = None
    game_winner: Seat | None = None


_LEGAL = (
    PlayCard(card=_ONZE_BASTOS),
    PlayCard(card=_TRES_COPES),
    PlayCard(card=_QUATRE_ESPASES),
)

_LEGAL_WITH_A_BET = (
    PlayCard(card=_ONZE_BASTOS),
    PlayCard(card=_TRES_COPES),
    PlayCard(card=_QUATRE_ESPASES),
    RaiseTruc(level=TrucLevel.TRUC),
)

_LEGAL_BETTING_RESPONSE = (AcceptTruc(), DeclineTruc(), RaiseTruc(level=TrucLevel.RETRUC))


@pytest.mark.parametrize("seed", range(20))
def test_the_chosen_action_is_always_legal(seed: int) -> None:
    agent = RandomAgent(Random(seed))
    action = agent.choose_action(_FakeView(legal_actions=_LEGAL))
    assert action in _LEGAL


def test_the_same_seed_chooses_the_same_action() -> None:
    view = _FakeView(legal_actions=_LEGAL)
    first = RandomAgent(Random(7)).choose_action(view)
    second = RandomAgent(Random(7)).choose_action(view)
    assert first == second


def test_an_empty_choice_of_actions_is_an_error() -> None:
    agent = RandomAgent(Random(0))
    with pytest.raises(ValueError, match="torn"):
        agent.choose_action(_FakeView(legal_actions=()))


@pytest.mark.parametrize("seed", range(20))
def test_the_agent_can_also_choose_to_raise_the_bet(seed: int) -> None:
    """No mira mai el `kind`: també pot triar cantar en lloc de jugar carta."""
    agent = RandomAgent(Random(seed))
    action = agent.choose_action(_FakeView(legal_actions=_LEGAL_WITH_A_BET))
    assert action in _LEGAL_WITH_A_BET


@pytest.mark.parametrize("seed", range(20))
def test_the_agent_can_respond_to_a_pending_bet(seed: int) -> None:
    agent = RandomAgent(Random(seed))
    view = _FakeView(
        legal_actions=_LEGAL_BETTING_RESPONSE,
        phase=Phase.TRUC_BETTING,
        pending_truc=TrucLevel.TRUC,
        truc_value=1,
        pending_truc_value=3,
    )
    action = agent.choose_action(view)
    assert action in _LEGAL_BETTING_RESPONSE

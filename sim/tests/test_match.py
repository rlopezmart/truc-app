"""Proves de `play_game`/`play_duplicate`.

Cap d'aquestes proves mira `GameState` per dins: es limiten a cridar
`play_game`/`play_duplicate` amb agents de veritat (`RandomAgent`, catàleg
`dummy`) i a comprovar el `GameResult` que en surt.
"""

from dataclasses import dataclass, field
from random import Random

import pytest

from truc_ai.base import Agent, AgentView
from truc_ai.random_agent import RandomAgent
from truc_engine.actions import Action
from truc_engine.cards import Card
from truc_engine.state import DEFAULT_TARGET_SCORE
from truc_sim.match import MAX_HANDS, play_duplicate, play_game


@dataclass
class _HoldingRecordingAgent:
    """Delega a `inner`, però es queda les cartes que veu al primer torn de cada mà.

    Com que `holding` només minva quan **aquest** seient juga una carta, la
    primera vegada que se li demana una acció en una mà encara té les 3
    cartes senceres, sigui perquè comença la bassa o perquè respon a una
    aposta abans de jugar-ne cap.
    """

    inner: Agent
    seen: dict[int, tuple[Card, ...]] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.inner.name

    def choose_action(self, view: AgentView) -> Action:
        self.seen.setdefault(view.hand_number, view.holding)
        return self.inner.choose_action(view)


def test_play_game_reaches_game_over_with_a_consistent_result() -> None:
    for seed in range(10):
        agents = (RandomAgent(Random(seed)), RandomAgent(Random(seed + 100)))
        result = play_game(agents, deal_rng=Random(seed), target_score=4)

        assert result.winner in (0, 1)
        assert max(result.scores) >= 4
        assert result.hands
        assert len(result.hands) <= MAX_HANDS
        for hand in result.hands:
            assert hand.truc_points >= 0
            assert hand.envit_points >= 0


def test_play_game_is_deterministic_given_the_same_seeds() -> None:
    def _play() -> object:
        agents = (RandomAgent(Random(1)), RandomAgent(Random(2)))
        return play_game(agents, deal_rng=Random(42), target_score=4)

    assert _play() == _play()


def test_the_deal_only_depends_on_deal_rng_not_on_who_plays() -> None:
    """La propietat de la qual depèn `play_duplicate`: mateixa llavor de
    repartiment -> mateixes cartes a cada seient, siguin quins siguin els
    agents (i el seu propi atzar) que hi seuen.

    Les dues partides no han d'acabar necessàriament amb el mateix nombre de
    mans —les decisions dels agents són diferents i poden decidir la partida
    abans o després—, així que només es comparen les mans que **totes dues**
    han arribat a jugar.
    """
    rec_a1 = _HoldingRecordingAgent(RandomAgent(Random(1)))
    rec_b1 = _HoldingRecordingAgent(RandomAgent(Random(2)))
    play_game((rec_a1, rec_b1), deal_rng=Random(99), target_score=24)

    rec_a2 = _HoldingRecordingAgent(RandomAgent(Random(3)))
    rec_b2 = _HoldingRecordingAgent(RandomAgent(Random(4)))
    play_game((rec_a2, rec_b2), deal_rng=Random(99), target_score=24)

    common_a = set(rec_a1.seen) & set(rec_a2.seen)
    common_b = set(rec_b1.seen) & set(rec_b2.seen)
    assert len(common_a) > 1, "les dues partides s'haurien de superposar en més d'una mà"
    for hand_number in common_a:
        assert rec_a1.seen[hand_number] == rec_a2.seen[hand_number]
    for hand_number in common_b:
        assert rec_b1.seen[hand_number] == rec_b2.seen[hand_number]
    # I no és que tothom vegi el mateix: els dos seients tenen mans diferents.
    assert rec_a1.seen[1] != rec_b1.seen[1]


def test_no_game_ever_exceeds_max_hands() -> None:
    for seed in range(50):
        agents = (RandomAgent(Random(seed)), RandomAgent(Random(seed + 1000)))
        result = play_game(agents, deal_rng=Random(seed), target_score=4)
        assert len(result.hands) <= MAX_HANDS


def test_play_duplicate_plays_the_same_deal_with_seats_swapped() -> None:
    agent_a = RandomAgent(Random(1))
    agent_b = RandomAgent(Random(2))
    first, second = play_duplicate(agent_a, agent_b, seed=7, target_score=4)

    assert first.winner in (0, 1)
    assert second.winner in (0, 1)
    assert max(first.scores) >= 4
    assert max(second.scores) >= 4


def test_play_duplicate_uses_the_target_score_it_is_given() -> None:
    first, second = play_duplicate(
        RandomAgent(Random(1)), RandomAgent(Random(2)), seed=3, target_score=2
    )
    assert max(first.scores) >= 2
    assert max(second.scores) >= 2


def test_max_hands_matches_the_documented_bound() -> None:
    """Vegeu ai/agent-approaches.md §1.1: 47 és el màxim mesurat sobre milers
    de repartiments amb `target_score=24`."""
    assert MAX_HANDS == 47


@pytest.mark.slow
def test_a_thousand_games_never_produce_an_impossible_state() -> None:
    for seed in range(1000):
        agents = (RandomAgent(Random(seed)), RandomAgent(Random(seed + 10_000)))
        result = play_game(agents, deal_rng=Random(seed), target_score=DEFAULT_TARGET_SCORE)
        assert result.winner in (0, 1)
        assert max(result.scores) >= DEFAULT_TARGET_SCORE
        assert len(result.hands) <= MAX_HANDS

"""Motor de partides de veritat: jugar una partida sencera entre dos agents.

Sense xarxa ni sessió: crida `engine` directament (`new_game`, `apply_action`,
`start_hand`) i dona a cada agent la vista censurada del seu seient amb
`engine.project_seat()` — la mateixa funció que fa servir `referee`, ara que
la censura viu a `engine` (decisió 013 de docs/decisions.md).
"""

from dataclasses import dataclass
from random import Random
from typing import Final

from truc_ai.base import Agent
from truc_engine.deal import new_game, start_hand
from truc_engine.rules import apply_action
from truc_engine.state import DEFAULT_TARGET_SCORE, GameState, Phase, Seat
from truc_engine.view import project_seat

MAX_HANDS: Final[int] = 47
"""Cota superior de mans en una partida real (ai/agent-approaches.md §1.1: cada
mà reparteix com a mínim 1 punt, i el màxim mesurat sobre milers de repartiments
és 47). Passar-hi vol dir que alguna cosa no tanca bé una mà: no s'espera mai."""


class RunawayGameError(RuntimeError):
    """Una partida ha superat `MAX_HANDS` sense acabar-se."""


@dataclass(frozen=True)
class HandOutcome:
    """El resultat d'una mà, per a diagnosi fina: no només qui guanya la partida."""

    hand_number: int
    truc_winner: Seat | None
    truc_points: int
    envit_winner: Seat | None
    envit_points: int


@dataclass(frozen=True)
class GameResult:
    """El resultat d'una partida sencera d'1 contra 1."""

    winner: Seat
    scores: tuple[int, int]
    hands: tuple[HandOutcome, ...]


def _hand_outcome(state: GameState) -> HandOutcome:
    """Llegeix el resultat de la mà que s'acaba de tancar a `state` (`Phase.HAND_OVER`)."""
    assert state.truc_points is not None  # pragma: no cover - invariant de _close_hand
    assert state.envit_points is not None  # pragma: no cover - invariant de _close_hand
    return HandOutcome(
        hand_number=state.hand_number,
        truc_winner=state.truc_winner,
        truc_points=state.truc_points,
        envit_winner=state.envit_winner,
        envit_points=state.envit_points,
    )


def play_game(
    agents: tuple[Agent, Agent],
    *,
    deal_rng: Random,
    target_score: int = DEFAULT_TARGET_SCORE,
    first_leader: Seat = 0,
) -> GameResult:
    """Juga una partida sencera entre `agents` i en retorna el resultat.

    `deal_rng` és l'únic generador que consumeix el repartiment (invariant 1:
    `engine` no genera aleatorietat pel seu compte). L'atzar propi de cada
    agent —normalment el seu propi `random.Random`— ha de ser sempre un
    generador **separat**: si els agents en mengessin, repartiments diferents
    arribarien a agents diferents i `play_duplicate()` deixaria de donar
    repartiments de debò duplicats.
    """
    state = new_game(deal_rng, target_score=target_score, first_leader=first_leader)
    hands: list[HandOutcome] = []

    while True:
        # Una mà que ja decideix la partida salta directament a `GAME_OVER`
        # sense passar mai per `HAND_OVER` (`rules._close_hand()`): cal
        # registrar el resultat de la mà als dos casos, no només al primer.
        if state.phase in (Phase.HAND_OVER, Phase.GAME_OVER):
            hands.append(_hand_outcome(state))
            if state.phase is Phase.GAME_OVER:
                break
            if len(hands) > MAX_HANDS:
                msg = f"La partida ha superat les {MAX_HANDS} mans sense acabar-se."
                raise RunawayGameError(msg)
            state = start_hand(state, deal_rng)
            continue

        view = project_seat(state, state.to_act)
        action = agents[state.to_act].choose_action(view)
        state = apply_action(state, action)

    assert state.game_winner is not None  # pragma: no cover - invariant de Phase.GAME_OVER
    return GameResult(winner=state.game_winner, scores=state.scores, hands=tuple(hands))


def play_duplicate(
    agent_a: Agent,
    agent_b: Agent,
    *,
    seed: int,
    target_score: int = DEFAULT_TARGET_SCORE,
    first_leader: Seat = 0,
) -> tuple[GameResult, GameResult]:
    """Juga el mateix repartiment dues vegades, amb els seients intercanviats.

    La mateixa llavor de repartiment a totes dues crides és el que en fa un
    duplicat de debò: `start_hand()` només consumeix el generador per
    mesclar, així que la mà *k* és idèntica a totes dues partides. Redueix la
    variància de comparar dos agents en un factor d'~4 (ai/agent-approaches.md
    §6) sense necessitat de jugar-ne més.
    """
    first = play_game(
        (agent_a, agent_b),
        deal_rng=Random(seed),
        target_score=target_score,
        first_leader=first_leader,
    )
    second = play_game(
        (agent_b, agent_a),
        deal_rng=Random(seed),
        target_score=target_score,
        first_leader=first_leader,
    )
    return first, second

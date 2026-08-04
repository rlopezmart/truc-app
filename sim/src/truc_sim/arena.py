"""Mesurar la força d'un agent per comparació (ai/agent-approaches.md §6).

Les relacions de força en jocs d'informació imperfecta **no són transitives**:
és perfectament possible que A guanyi B, B guanyi C i C guanyi A. Sense un
calculador de millor resposta (fita 6), l'única manera raonable de mesurar un
agent és jugar-lo molt contra una piscina d'oponents fixa i mirar l'interval
de confiança, no un únic percentatge de victòries contra el darrer agent que
s'ha entrenat.

`run_match()` juga `games` repartiments duplicats (`sim.match.play_duplicate`)
entre dos agents del catàleg d'`ai` i en resumeix el percentatge de
victòries, l'interval de confiança, una diferència d'Elo ancorada a `dummy` i
els punts de marge per mà. Paral·lelitzable amb `ProcessPoolExecutor`: cada
repartiment té la seva pròpia llavor derivada de la llavor mestra i no hi ha
cap estat compartit entre processos.
"""

import math
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from random import Random
from typing import Final

from truc_ai import build_agent
from truc_engine.state import DEFAULT_TARGET_SCORE, Seat
from truc_sim.match import GameResult, play_duplicate

FROZEN_OPPONENTS: Final[tuple[str, ...]] = ("dummy",)
"""La piscina d'oponents congelats contra la qual es mesura sempre. Mai només
contra l'últim agent entrenat: és així com els cicles passen desapercebuts
durant setmanes. Només `dummy` per ara —és l'únic agent de referència que hi
ha al catàleg— però qualsevol agent futur s'hi hauria d'afegir en calibrar-se."""

_Z95: Final[float] = 1.959963985
"""Quantil normal per a un interval de confiança del 95%."""


@dataclass(frozen=True)
class MatchStats:
    """El resultat de mesurar `agent_name` contra `opponent_name`."""

    agent_name: str
    opponent_name: str

    games: int
    """Repartiments duplicats jugats: `2 * games` partides individuals en total."""

    wins: int
    losses: int

    win_rate: float
    """Fracció de victòries d'`agent_name` sobre les `2 * games` partides."""

    win_rate_margin: float
    """Marge de l'interval de confiança del 95% sobre `win_rate`.

    Amb 10.000 partides duplicades hauria de rondar ±0,01 (ai/agent-approaches.md
    §6); si és molt més gran, calen més partides abans de treure'n cap
    conclusió."""

    elo_diff: float
    """Diferència d'Elo estimada a partir de `win_rate` (fórmula logística
    estàndard). `+inf`/`-inf` si `win_rate` és `1.0`/`0.0`. Només té sentit
    absolut quan `opponent_name` és l'ancoratge (`dummy`, Elo 0)."""

    avg_point_margin_per_hand: float
    """Punts nets a favor d'`agent_name` (truc + envits), per mà jugada.

    No és l'explotabilitat de §6 —calcular-la de debò demana el calculador de
    millor resposta de la fita 6— però és una senyal contínua barata, més
    sensible que `win_rate` quan dos agents es porten poc."""


def _elo_diff(win_rate: float) -> float:
    """La diferència d'Elo que explica `win_rate` (fórmula logística estàndard)."""
    if win_rate <= 0.0:
        return float("-inf")
    if win_rate >= 1.0:
        return float("inf")
    return -400.0 * math.log10(1.0 / win_rate - 1.0)


def _hand_point_margin(result: GameResult, agent_seat: Seat) -> int:
    """Punts nets a favor d'`agent_seat` (truc + envits) sumats sobre `result.hands`."""
    opponent_seat = 1 - agent_seat
    margin = 0
    for hand in result.hands:
        if hand.truc_winner == agent_seat:
            margin += hand.truc_points
        elif hand.truc_winner == opponent_seat:
            margin -= hand.truc_points
        if hand.envit_winner == agent_seat:
            margin += hand.envit_points
        elif hand.envit_winner == opponent_seat:
            margin -= hand.envit_points
    return margin


def _play_one(
    agent_name: str, opponent_name: str, seed: int, target_score: int
) -> tuple[GameResult, GameResult]:
    """Juga un repartiment duplicat.

    Funció de mòdul, no una lambda ni un mètode: `ProcessPoolExecutor` l'ha de
    poder importar (fer-ne *pickle*) a cada procés treballador.
    """
    agent = build_agent(agent_name, Random(seed))
    opponent = build_agent(opponent_name, Random(seed + 1))
    return play_duplicate(agent, opponent, seed=seed, target_score=target_score)


def _derive_seeds(seed: int, games: int) -> list[int]:
    """Una llavor pròpia per repartiment duplicat, derivada de `seed` de manera
    reproduïble i independent de quants treballadors en facin la feina."""
    rng = Random(seed)
    return [rng.randrange(2**63) for _ in range(games)]


def _summarise(
    agent_name: str,
    opponent_name: str,
    pairs: Sequence[tuple[GameResult, GameResult]],
) -> MatchStats:
    wins = 0
    losses = 0
    margin_total = 0

    for first, second in pairs:
        # A la primera partida del duplicat, `agent_name` seu al seient 0;
        # a la segona, l'ha intercanviat i seu al seient 1.
        for result, agent_seat in ((first, 0), (second, 1)):
            if result.winner == agent_seat:
                wins += 1
            else:
                losses += 1
            margin_total += _hand_point_margin(result, agent_seat)

    decided = wins + losses
    win_rate = wins / decided if decided else 0.0
    margin = _Z95 * math.sqrt(win_rate * (1 - win_rate) / decided) if decided else 0.0
    total_hands = sum(len(result.hands) for pair in pairs for result in pair)
    avg_margin = margin_total / total_hands if total_hands else 0.0

    return MatchStats(
        agent_name=agent_name,
        opponent_name=opponent_name,
        games=len(pairs),
        wins=wins,
        losses=losses,
        win_rate=win_rate,
        win_rate_margin=margin,
        elo_diff=_elo_diff(win_rate),
        avg_point_margin_per_hand=avg_margin,
    )


def run_match(
    agent_name: str,
    opponent_name: str,
    *,
    games: int,
    seed: int,
    workers: int = 1,
    target_score: int = DEFAULT_TARGET_SCORE,
) -> MatchStats:
    """Juga `games` repartiments duplicats entre `agent_name` i `opponent_name`.

    Cada repartiment fa servir una llavor pròpia derivada de `seed`, així que
    el resultat és reproduïble donada la mateixa `seed` i no depèn de
    `workers`: el mateix nombre de partides amb la mateixa llavor dona
    exactament el mateix `MatchStats` en sèrie que en paral·lel.
    """
    if games < 1:
        msg = f"Calen com a mínim 1 repartiment duplicat, i se n'han demanat {games}."
        raise ValueError(msg)

    seeds = _derive_seeds(seed, games)
    pairs: list[tuple[GameResult, GameResult]]
    if workers <= 1:
        pairs = [_play_one(agent_name, opponent_name, s, target_score) for s in seeds]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            pairs = list(
                pool.map(
                    _play_one,
                    [agent_name] * games,
                    [opponent_name] * games,
                    seeds,
                    [target_score] * games,
                )
            )

    return _summarise(agent_name, opponent_name, pairs)

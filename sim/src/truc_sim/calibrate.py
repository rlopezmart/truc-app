"""Calibratge de la política paramètrica per pujada de turó (§3-D, §5 passa 2).

Cerca local (*hill-climbing* amb pertorbacions gaussianes) sobre els pesos de
`PolicyParams`, mesurant cada candidat contra una piscina d'oponents fixa amb
`sim.match.play_duplicate`. **No és** el *fictitious play* complet que
descriu ai/agent-approaches.md §3-D —jugar contra la mitjana històrica
d'oponents en lloc de contra un de fix, per evitar cicles— però ja dona un
oponent clarament millor que l'atzar i interpretable, i un punt de partida
raonable per a qualsevol enfocament posterior (opcions B, C i F).

Calibrar-ho contra `engine` directament, no `ai.fasthand`: a l'escala
d'aquest calibratge (desenes d'iteracions, desenes de repartiments
duplicats cadascuna) `engine` ja és prou ràpid, i `fasthand` només gestiona
una mà, no una partida sencera —integrar-lo aquí voldria dir reconstruir el
bucle de repartiment de mans que `sim.match.play_game` ja fa. Queda com a
infraestructura per quan calgui una cerca a més escala (fita 6).
"""

import argparse
import random
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from truc_ai import AGENT_NAMES
from truc_ai.catalog import build_agent
from truc_ai.policy import ACTION_CATEGORIES, PolicyParams, heuristic_prior
from truc_ai.policy_agent import PolicyAgent
from truc_engine.state import DEFAULT_TARGET_SCORE
from truc_sim.match import play_duplicate

_DEFAULT_STEP: Final[float] = 0.6
_MUTATIONS_PER_CANDIDATE: Final[int] = 3


@dataclass(frozen=True)
class CalibrationResult:
    """El resultat d'una passada de calibratge."""

    params: PolicyParams
    win_rate: float
    """Fracció de victòries del millor candidat contra `opponent`, sobre el
    lot d'avaluació fix (vegeu `calibrate()`)."""
    iterations: int


def _mutate(params: PolicyParams, rng: random.Random, *, step: float) -> PolicyParams:
    """Un candidat veí: pertorba unes quantes coordenades a l'atzar amb soroll gaussià."""
    weights = {category: list(values) for category, values in params.weights.items()}
    for _ in range(_MUTATIONS_PER_CANDIDATE):
        category = rng.choice(ACTION_CATEGORIES)
        index = rng.randrange(len(weights[category]))
        weights[category][index] += rng.gauss(0.0, step)
    return PolicyParams(weights={category: tuple(v) for category, v in weights.items()})


def _win_rate_against(
    params: PolicyParams,
    opponent_name: str,
    *,
    games: int,
    seed: int,
    target_score: int,
) -> float:
    """Fracció de victòries de `params` contra `opponent_name`, sobre `games`
    repartiments duplicats (2 partides cadascun): el mateix lot exacte de
    llavors cada vegada que es crida amb la mateixa `seed`, perquè comparar
    dos candidats sigui una comparació justa i no soroll de repartiment."""
    wins = 0
    for offset in range(games):
        game_seed = seed + offset
        agent = PolicyAgent(random.Random(game_seed), params=params)
        opponent = build_agent(opponent_name, random.Random(game_seed + 1))
        first, second = play_duplicate(agent, opponent, seed=game_seed, target_score=target_score)
        wins += int(first.winner == 0) + int(second.winner == 1)
    return wins / (2 * games)


def calibrate(
    *,
    iterations: int = 40,
    games_per_evaluation: int = 60,
    seed: int = 0,
    target_score: int = 12,
    opponent: str = "dummy",
    step: float = _DEFAULT_STEP,
    start: PolicyParams | None = None,
) -> CalibrationResult:
    """Puja de turó sobre `PolicyParams`, començant a `start` (`heuristic_prior()`
    si no se'n dona cap).

    Una cerca local pura des de **tots els pesos a zero**
    (`default_params()`) no convergeix en un temps raonable: el senyal hi és
    (`heuristic_prior()` sol ja guanya ~62% contra `dummy`), però trobar-lo
    per pujada de turó des de zero demanaria moltes més iteracions de les
    que val la pena pagar aquí. Partir del prior interpretable de §3-D i
    calibrar-ne els coeficients exactes és, de fet, exactament el que
    proposa l'opció D.

    A cada iteració es prova un veí mutat i es conserva només si guanya més
    sovint que el millor actual contra `opponent`. **Cada iteració fa servir
    un lot d'avaluació nou** (`best` i `candidate` sempre sobre el mateix
    lot, però un de diferent a cada iteració): reutilitzar sempre el mateix
    lot fa que la cerca en memoritzi les particularitats en lloc d'aprendre
    una estratègia que generalitzi —exactament el que es va observar la
    primera vegada que es va calibrar així (0,625 sobre el lot fix, 0,54
    contra un lot independent). El cost és avaluar `best` dues vegades per
    iteració en lloc d'arrossegar-ne la puntuació antiga; és un preu petit
    per no confondre soroll de repartiment amb millora de debò.
    """
    rng = random.Random(seed)
    best = heuristic_prior() if start is None else start

    for iteration in range(iterations):
        eval_seed = seed * 1_000_003 + iteration * games_per_evaluation * 2 + 1
        candidate = _mutate(best, rng, step=step)

        best_rate = _win_rate_against(
            best, opponent, games=games_per_evaluation, seed=eval_seed, target_score=target_score
        )
        candidate_rate = _win_rate_against(
            candidate,
            opponent,
            games=games_per_evaluation,
            seed=eval_seed,
            target_score=target_score,
        )
        if candidate_rate > best_rate:
            best = candidate

    final_seed = seed * 1_000_003 + iterations * games_per_evaluation * 2 + 1
    final_rate = _win_rate_against(
        best, opponent, games=games_per_evaluation, seed=final_seed, target_score=target_score
    )
    return CalibrationResult(params=best, win_rate=final_rate, iterations=iterations)


def main(argv: Sequence[str] | None = None) -> int:
    """`uv run python -m truc_sim.calibrate --iterations 80 --seed 7 --out ...`"""
    parser = argparse.ArgumentParser(
        prog="truc_sim.calibrate",
        description="Calibra la política paramètrica per pujada de turó contra un oponent.",
    )
    parser.add_argument("--iterations", type=int, default=80)
    parser.add_argument("--games-per-evaluation", type=int, default=60)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--target-score", type=int, default=DEFAULT_TARGET_SCORE)
    parser.add_argument("--opponent", default="dummy", choices=AGENT_NAMES)
    parser.add_argument("--out", required=True, type=Path, metavar="FITXER")
    args = parser.parse_args(argv)

    result = calibrate(
        iterations=args.iterations,
        games_per_evaluation=args.games_per_evaluation,
        seed=args.seed,
        target_score=args.target_score,
        opponent=args.opponent,
    )
    result.params.save(args.out)
    print(
        f"Calibrat en {result.iterations} iteracions. Victòries contra "
        f"{args.opponent} sobre un lot final independent: {result.win_rate:.1%}. "
        f"Escrit a {args.out}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

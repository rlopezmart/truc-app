"""Interfície de línia d'ordres: `uv run python -m truc_sim`.

Executa `run_match()` entre un agent i, per defecte, tota la piscina
d'oponents congelats (`FROZEN_OPPONENTS`), i n'imprimeix les estadístiques.
"""

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict

from truc_ai import AGENT_NAMES
from truc_sim.arena import FROZEN_OPPONENTS, MatchStats, run_match


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="truc_sim",
        description="Mesurar la força d'un agent del catàleg per comparació.",
    )
    parser.add_argument("--a", required=True, choices=AGENT_NAMES, help="agent a mesurar")
    parser.add_argument(
        "--b",
        default=None,
        choices=AGENT_NAMES,
        help="oponent; per defecte, tota la piscina d'oponents congelats",
    )
    parser.add_argument(
        "--games", type=int, default=1000, help="repartiments duplicats a jugar (per defecte 1000)"
    )
    parser.add_argument("--seed", type=int, required=True, help="llavor dels repartiments")
    parser.add_argument("--workers", type=int, default=1, help="processos en paral·lel")
    parser.add_argument("--target-score", type=int, default=24)
    parser.add_argument("--json", default=None, metavar="FITXER", help="escriu els resultats aquí")
    return parser.parse_args(argv)


def _report(stats: MatchStats) -> str:
    return (
        f"{stats.agent_name} contra {stats.opponent_name}: "
        f"{stats.win_rate:.1%} ± {stats.win_rate_margin:.1%} "
        f"({stats.wins}-{stats.losses} sobre {stats.games} duplicats), "
        f"Elo {stats.elo_diff:+.0f}, "
        f"{stats.avg_point_margin_per_hand:+.2f} punts/mà"
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    opponents = [str(args.b)] if args.b is not None else list(FROZEN_OPPONENTS)

    all_stats = [
        run_match(
            str(args.a),
            opponent,
            games=int(args.games),
            seed=int(args.seed),
            workers=int(args.workers),
            target_score=int(args.target_score),
        )
        for opponent in opponents
    ]

    for stats in all_stats:
        print(_report(stats))

    if args.json is not None:
        with open(str(args.json), "w") as handle:
            json.dump([asdict(stats) for stats in all_stats], handle, indent=2, ensure_ascii=False)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

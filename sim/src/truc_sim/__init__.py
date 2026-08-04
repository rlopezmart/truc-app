"""Paquet `truc_sim`. Vegeu sim/README.md."""

from truc_sim.arena import FROZEN_OPPONENTS, MatchStats, run_match
from truc_sim.match import (
    MAX_HANDS,
    GameResult,
    HandOutcome,
    RunawayGameError,
    play_duplicate,
    play_game,
)

__version__ = "0.1.0"

__all__ = [
    "FROZEN_OPPONENTS",
    "MAX_HANDS",
    "GameResult",
    "HandOutcome",
    "MatchStats",
    "RunawayGameError",
    "__version__",
    "play_duplicate",
    "play_game",
    "run_match",
]

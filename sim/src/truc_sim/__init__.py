"""Paquet `truc_sim`. Vegeu sim/README.md."""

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
    "MAX_HANDS",
    "GameResult",
    "HandOutcome",
    "RunawayGameError",
    "__version__",
    "play_duplicate",
    "play_game",
]

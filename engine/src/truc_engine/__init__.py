"""Paquet `truc_engine`. Vegeu engine/README.md.

Motor de regles pur del Truc Balear: sense entrada/sortida, sense estat global
i sense aleatorietat pròpia. Aquest mòdul reexporta l'API pública; la resta de
mòduls es consideren detall d'implementació.
"""

from truc_engine.actions import Action, PlayCard
from truc_engine.cards import DECK, Card, Rank, Suit
from truc_engine.errors import IllegalActionError
from truc_engine.hierarchy import HIERARCHY, strength
from truc_engine.state import (
    CARDS_PER_HAND,
    DEFAULT_TARGET_SCORE,
    NUM_SEATS,
    TRICKS_PER_HAND,
    GameState,
    Phase,
    PlayedCard,
    Seat,
    Trick,
    opponent,
)

__version__ = "0.1.0"

__all__ = [
    "CARDS_PER_HAND",
    "DECK",
    "DEFAULT_TARGET_SCORE",
    "HIERARCHY",
    "NUM_SEATS",
    "TRICKS_PER_HAND",
    "Action",
    "Card",
    "GameState",
    "IllegalActionError",
    "Phase",
    "PlayCard",
    "PlayedCard",
    "Rank",
    "Seat",
    "Suit",
    "Trick",
    "__version__",
    "opponent",
    "strength",
]

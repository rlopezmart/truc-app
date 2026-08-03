"""Paquet `truc_engine`. Vegeu engine/README.md.

Motor de regles pur del Truc Balear: sense entrada/sortida, sense estat global
i sense aleatorietat pròpia. Aquest mòdul reexporta l'API pública; la resta de
mòduls es consideren detall d'implementació.
"""

from truc_engine.actions import AcceptTruc, Action, DeclineTruc, PlayCard, RaiseTruc
from truc_engine.betting import (
    TRUC_LADDER,
    TRUC_LEVEL_LABEL,
    TRUC_POINTS,
    TrucLevel,
    next_truc,
    truc_value,
)
from truc_engine.cards import DECK, Card, Rank, Suit
from truc_engine.deal import new_game, start_hand
from truc_engine.errors import IllegalActionError
from truc_engine.hierarchy import HIERARCHY, strength
from truc_engine.rules import apply_action, legal_actions
from truc_engine.scoring import hand_winner, trick_results
from truc_engine.state import (
    ACTIVE_PHASES,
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
from truc_engine.tricks import resolve_trick

__version__ = "0.1.0"

__all__ = [
    "ACTIVE_PHASES",
    "CARDS_PER_HAND",
    "DECK",
    "DEFAULT_TARGET_SCORE",
    "HIERARCHY",
    "NUM_SEATS",
    "TRICKS_PER_HAND",
    "TRUC_LADDER",
    "TRUC_LEVEL_LABEL",
    "TRUC_POINTS",
    "AcceptTruc",
    "Action",
    "Card",
    "DeclineTruc",
    "GameState",
    "IllegalActionError",
    "Phase",
    "PlayCard",
    "PlayedCard",
    "RaiseTruc",
    "Rank",
    "Seat",
    "Suit",
    "Trick",
    "TrucLevel",
    "__version__",
    "apply_action",
    "hand_winner",
    "legal_actions",
    "new_game",
    "next_truc",
    "opponent",
    "resolve_trick",
    "start_hand",
    "strength",
    "trick_results",
    "truc_value",
]

"""Els missatges del protocol entre el `referee` i els clients.

Aquests models són la font de veritat del protocol: vegeu
[docs/ws-protocol.md](../../../docs/ws-protocol.md). Els tipus de TypeScript
del frontend, quan n'hi hagi, s'han de generar a partir d'aquí.

Humans i agents d'IA fan servir exactament aquests mateixos missatges
(invariant 3 de `CLAUDE.md`).
"""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from truc_engine.actions import Action
from truc_engine.betting import TrucLevel
from truc_engine.cards import Card
from truc_engine.state import GameState, Phase, PlayedCard, Seat, Trick


class _Message(BaseModel):
    """Base de tots els missatges: immutables i sense camps sobrers."""

    model_config = ConfigDict(frozen=True, extra="forbid")


# --------------------------------------------------------------------------
# Client -> servidor
# --------------------------------------------------------------------------


class JoinGame(_Message):
    """Demanar seient en una partida."""

    type: Literal["join_game"] = "join_game"
    game_id: str
    player_name: str | None = None
    target_score: Annotated[int, Field(ge=1)] | None = None
    """Només es té en compte si la partida encara no existeix."""


class PlayerAction(_Message):
    """Fer una acció. Ha de ser una de les de `PlayerView.legal_actions`."""

    type: Literal["player_action"] = "player_action"
    action: Action


type ClientMessage = Annotated[JoinGame | PlayerAction, Field(discriminator="type")]


# --------------------------------------------------------------------------
# Servidor -> client
# --------------------------------------------------------------------------


class Welcome(_Message):
    """Confirmació d'entrada, amb el seient assignat."""

    type: Literal["welcome"] = "welcome"
    game_id: str
    seat: Seat
    player_name: str | None = None


class PlayerView(_Message):
    """L'estat de la partida tal com el veu **un** jugador.

    Aquest model no conté mai cap carta oculta. De l'oponent només se'n diu
    quantes cartes li queden, no pas quines. Només es construeix a
    `projection.py` (invariant 4 de `CLAUDE.md`).
    """

    type: Literal["player_view"] = "player_view"

    game_id: str
    seat: Seat
    """El seient de qui rep el missatge."""

    holding: tuple[Card, ...]
    """Les cartes de qui rep el missatge. Les d'ell i prou."""

    opponent_card_count: int
    """Quantes cartes li queden a l'oponent. Mai quines."""

    current_trick: tuple[PlayedCard, ...]
    tricks: tuple[Trick, ...]

    scores: tuple[int, int]
    target_score: int
    hand_number: int
    hand_leader: Seat
    leader: Seat
    to_act: Seat
    phase: Phase

    truc_level: TrucLevel
    """El graó **acceptat** de l'escala del truc. Públic: s'ha cantat en veu alta."""

    pending_truc: TrucLevel | None
    """El graó proposat i encara sense resposta. `None` fora de `Phase.TRUC_BETTING`."""

    truc_value: int
    """Els punts que val ara mateix el truc de la mà, segons `truc_level`."""

    pending_truc_value: int | None
    """Els punts que passaria a valer si s'accepta `pending_truc`. `None` si no n'hi ha cap."""

    your_turn: bool
    legal_actions: tuple[Action, ...]
    """Buida si no és el torn de qui rep el missatge."""

    truc_winner: Seat | None
    game_winner: Seat | None


class EventKind(StrEnum):
    """Què ha passat. Serveix per animacions i per l'historial."""

    CARD_PLAYED = "card_played"
    TRICK_RESOLVED = "trick_resolved"
    HAND_RESOLVED = "hand_resolved"
    HAND_DEALT = "hand_dealt"
    GAME_RESOLVED = "game_resolved"
    TRUC_RAISED = "truc_raised"
    TRUC_ACCEPTED = "truc_accepted"
    TRUC_DECLINED = "truc_declined"


class GameEvent(_Message):
    """Un fet concret de la partida, per damunt de la vista.

    Cap camp d'aquí no revela informació oculta: les cartes que hi surten són
    les que ja han passat per la taula.
    """

    type: Literal["game_event"] = "game_event"
    kind: EventKind
    seat: Seat | None = None
    card: Card | None = None
    winner: Seat | None = None
    bet: TrucLevel | None = None
    """El graó cantat o acceptat a `TRUC_RAISED`/`TRUC_ACCEPTED`. `None` si no ve al cas."""

    points: int | None = None
    """Punts sumats a `HAND_RESOLVED`/`GAME_RESOLVED` o pagats a `TRUC_DECLINED`."""

    message: str


class ActionRejected(_Message):
    """L'acció no s'ha aplicat, i l'estat no s'ha mogut."""

    type: Literal["action_rejected"] = "action_rejected"
    reason: str


type ServerMessage = Annotated[
    Welcome | PlayerView | GameEvent | ActionRejected,
    Field(discriminator="type"),
]


__all__ = [
    "ActionRejected",
    "ClientMessage",
    "EventKind",
    "GameEvent",
    "GameState",
    "JoinGame",
    "PlayerAction",
    "PlayerView",
    "ServerMessage",
    "Welcome",
]

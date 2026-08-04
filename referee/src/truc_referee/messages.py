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
from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card
from truc_engine.envit import EnvitPair
from truc_engine.state import EnvitShowdown, GameState, Phase, PlayedCard, Seat, Trick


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
    opponent: str | None = None
    """Nom d'un agent del catàleg (`truc_ai.AGENT_CATALOG`) perquè el `referee` l'assegui al
    seient lliure i el condueixi ell mateix, en lloc d'esperar un altre client (decisió 014).
    Només es té en compte si el seient encara és lliure quan arriba aquest missatge."""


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

    envit_level: EnvitLevel
    """El graó dels envits que es pagaria ara mateix. Públic un cop hi ha hagut
    una ronda: s'ha cantat en veu alta."""

    pending_envit: EnvitLevel | None
    """El graó d'envit proposat i encara sense resposta. `None` fora de
    `Phase.ENVIT_BETTING`."""

    envit_value: int
    """Els punts que val ara mateix l'envit de la mà, segons `envit_level`."""

    pending_envit_value: int | None
    """Els punts que passaria a valer si s'accepta `pending_envit`. `None` si no n'hi ha cap."""

    envit_opener: Seat | None
    """Qui ha obert la ronda d'envits d'aquesta mà. `None` si encara no s'hi ha envidat."""

    envit_declined_by: Seat | None
    """Qui ha rebutjat la ronda d'envits d'aquesta mà, o `None` si no se n'ha rebutjat cap
    (ni cantat, ni acceptada). Públic: a la taula tothom ha sentit el «no la veig». Sense
    aquest camp, un envit acceptat i un envit rebutjat es veuen idèntics un cop tancada la
    ronda —mateix `envit_level`, mateix `pending_envit`— tot i que un ja ha pagat els punts
    i l'altre encara els deu al tancament de la mà."""

    last_truc_raiser: Seat | None
    """Qui ha pujat el truc l'últim, a tota la mà. `None` si encara no s'ha cantat cap
    truc. Públic pel mateix motiu que `envit_declined_by`: s'ha cantat en veu alta, i encara
    que ja és derivable de `legal_actions`, fer-ho explícit estalvia que cada client ho
    torni a deduir."""

    your_envit: EnvitPair
    """La teva millor parella d'envit, calculada sobre les teves pròpies cartes
    repartides. Mai les de l'oponent."""

    your_turn: bool
    legal_actions: tuple[Action, ...]
    """Buida si no és el torn de qui rep el missatge."""

    truc_winner: Seat | None
    truc_points: int | None
    """Els punts de truc realment atorgats en tancar l'última mà. `None` mentre es
    juga, o `0` si els envits ja havien decidit la mà."""

    envit_winner: Seat | None
    envit_points: int | None
    envit_showdown: EnvitShowdown | None
    """Qui ha mostrat què al recompte dels envits de l'última mà. `None` si no
    s'hi ha envidat, o si l'envit s'ha rebutjat."""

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
    ENVIT_RAISED = "envit_raised"
    ENVIT_ACCEPTED = "envit_accepted"
    ENVIT_DECLINED = "envit_declined"
    ENVIT_RESOLVED = "envit_resolved"
    """El recompte dels envits d'una mà, amb el `showdown` si n'hi ha hagut."""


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
    truc: TrucLevel | None = None
    """El graó cantat o acceptat a `TRUC_RAISED`/`TRUC_ACCEPTED`. `None` si no ve al cas."""

    envit: EnvitLevel | None = None
    """El graó cantat o acceptat a `ENVIT_RAISED`/`ENVIT_ACCEPTED`. `None` si no ve al cas."""

    showdown: EnvitShowdown | None = None
    """El recompte dels envits, a `ENVIT_RESOLVED`. `None` si l'envit s'ha rebutjat:
    llavors ningú ensenya res."""

    points: int | None = None
    """Punts sumats a `HAND_RESOLVED`/`GAME_RESOLVED`/`ENVIT_RESOLVED`."""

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

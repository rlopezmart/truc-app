"""La interfície que ha de complir tot agent d'IA.

Dos `Protocol` estructurals: cap dels dos importa res fora de `truc_engine`
(invariant 2 de `CLAUDE.md`).
"""

from typing import Protocol

from truc_engine.actions import Action
from truc_engine.cards import Card
from truc_engine.state import Phase, PlayedCard, Seat, Trick


class AgentView(Protocol):
    """La vista censurada, vista des de l'agent.

    És un `Protocol` estructural a posta: `truc_referee.PlayerView` el compleix
    sense que `ai` hagi d'importar `referee` (invariant 2 del DAG). Els membres
    es declaren com a propietats de només lectura perquè un atribut normal
    d'un model Pydantic ja els satisfà.
    """

    @property
    def seat(self) -> Seat: ...
    @property
    def holding(self) -> tuple[Card, ...]: ...
    @property
    def opponent_card_count(self) -> int: ...
    @property
    def current_trick(self) -> tuple[PlayedCard, ...]: ...
    @property
    def tricks(self) -> tuple[Trick, ...]: ...
    @property
    def scores(self) -> tuple[int, int]: ...
    @property
    def target_score(self) -> int: ...
    @property
    def hand_number(self) -> int: ...
    @property
    def hand_leader(self) -> Seat: ...
    @property
    def leader(self) -> Seat: ...
    @property
    def to_act(self) -> Seat: ...
    @property
    def phase(self) -> Phase: ...
    @property
    def your_turn(self) -> bool: ...
    @property
    def legal_actions(self) -> tuple[Action, ...]: ...
    @property
    def hand_winner(self) -> Seat | None: ...
    @property
    def game_winner(self) -> Seat | None: ...


class Agent(Protocol):
    """Un jugador automàtic. Tria d'entre `view.legal_actions` i prou."""

    @property
    def name(self) -> str: ...
    def choose_action(self, view: AgentView) -> Action: ...

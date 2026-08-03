"""L'estat autoritatiu d'una partida en curs.

La sessió és l'amo de l'estat i de l'aleatorietat. Tot el que sigui decidir si
una jugada val o qui guanya una bassa es pregunta a `engine`: aquí no hi ha ni
una regla del joc (invariant 3 de `CLAUDE.md`).
"""

from random import Random

from truc_engine.actions import Action
from truc_engine.deal import new_game, start_hand
from truc_engine.errors import IllegalActionError
from truc_engine.rules import apply_action
from truc_engine.state import (
    DEFAULT_TARGET_SCORE,
    NUM_SEATS,
    GameState,
    Phase,
    Seat,
)
from truc_referee.messages import EventKind, GameEvent, PlayerView
from truc_referee.projection import project


class GameFullError(Exception):
    """S'ha demanat seient en una partida que ja té tots els seients ocupats."""


class GameSession:
    """Una partida d'1 contra 1 amb el seu estat, els seus seients i el seu atzar."""

    def __init__(
        self,
        game_id: str,
        rng: Random,
        *,
        target_score: int = DEFAULT_TARGET_SCORE,
    ) -> None:
        self._game_id = game_id
        self._rng = rng
        self._state = new_game(rng, target_score=target_score)
        self._names: dict[Seat, str | None] = {}

    @property
    def game_id(self) -> str:
        return self._game_id

    @property
    def state(self) -> GameState:
        """L'estat complet. **No s'envia mai a un client tal com és.**"""
        return self._state

    @property
    def is_full(self) -> bool:
        return len(self._names) >= NUM_SEATS

    @property
    def occupied_seats(self) -> tuple[Seat, ...]:
        return tuple(sorted(self._names))

    def name_of(self, seat: Seat) -> str:
        """Com es diu qui seu aquí, o un nom per defecte si no n'ha dit cap."""
        return self._names.get(seat) or f"Jugador {seat + 1}"

    def join(self, player_name: str | None = None) -> Seat:
        """Asseu algú al primer seient lliure i el retorna."""
        for seat in range(NUM_SEATS):
            if seat not in self._names:
                self._names[seat] = player_name
                return seat
        msg = f"La partida {self._game_id} ja té els {NUM_SEATS} seients ocupats."
        raise GameFullError(msg)

    def leave(self, seat: Seat) -> None:
        """Allibera un seient. L'estat de la partida no es toca."""
        self._names.pop(seat, None)

    def view(self, seat: Seat) -> PlayerView:
        """La vista censurada d'aquest seient."""
        return project(self._state, seat, game_id=self._game_id)

    def submit(self, seat: Seat, action: Action) -> tuple[GameEvent, ...]:
        """Aplica una acció d'un seient i retorna què ha passat.

        Llança `IllegalActionError` si no és el torn d'aquest seient o si
        l'acció no és legal. Quan això passa l'estat es queda igual.
        """
        if self._state.phase is not Phase.PLAYING:
            msg = "Ara mateix no s'accepten accions en aquesta partida."
            raise IllegalActionError(msg)
        if self._state.to_act != seat:
            msg = f"No és el torn de {self.name_of(seat)}."
            raise IllegalActionError(msg)

        before = self._state
        after = apply_action(before, action)
        self._state = after

        events = list(self._describe(before, after, seat, action))
        if after.phase is Phase.HAND_OVER:
            self._state = start_hand(after, self._rng)
            events.append(
                GameEvent(
                    kind=EventKind.HAND_DEALT,
                    message=f"Mà {self._state.hand_number}: comença "
                    f"{self.name_of(self._state.hand_leader)}.",
                )
            )
        return tuple(events)

    def _describe(
        self,
        before: GameState,
        after: GameState,
        seat: Seat,
        action: Action,
    ) -> list[GameEvent]:
        """Tradueix una transició a esdeveniments, sense revelar res d'ocult."""
        events = [
            GameEvent(
                kind=EventKind.CARD_PLAYED,
                seat=seat,
                card=action.card,
                message=f"{self.name_of(seat)} juga {action.card}.",
            )
        ]

        if len(after.tricks) > len(before.tricks):
            winner = after.tricks[-1].winner
            events.append(
                GameEvent(
                    kind=EventKind.TRICK_RESOLVED,
                    winner=winner,
                    message=(
                        f"Bassa {len(after.tricks)}: empat."
                        if winner is None
                        else f"Bassa {len(after.tricks)}: la guanya {self.name_of(winner)}."
                    ),
                )
            )

        if after.phase in (Phase.HAND_OVER, Phase.GAME_OVER):
            assert after.hand_winner is not None
            events.append(
                GameEvent(
                    kind=EventKind.HAND_RESOLVED,
                    winner=after.hand_winner,
                    message=(
                        f"{self.name_of(after.hand_winner)} guanya la mà i suma 1 punt "
                        f"({after.scores[0]}-{after.scores[1]})."
                    ),
                )
            )

        if after.phase is Phase.GAME_OVER:
            assert after.game_winner is not None
            events.append(
                GameEvent(
                    kind=EventKind.GAME_RESOLVED,
                    winner=after.game_winner,
                    message=(
                        f"{self.name_of(after.game_winner)} guanya la partida "
                        f"{after.scores[0]}-{after.scores[1]}."
                    ),
                )
            )

        return events

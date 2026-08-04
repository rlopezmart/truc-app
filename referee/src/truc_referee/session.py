"""L'estat autoritatiu d'una partida en curs.

La sessió és l'amo de l'estat i de l'aleatorietat. Tot el que sigui decidir si
una jugada val o qui guanya una bassa es pregunta a `engine`: aquí no hi ha ni
una regla del joc (invariant 3 de `CLAUDE.md`).
"""

from random import Random

from truc_engine.actions import (
    AcceptEnvit,
    AcceptTruc,
    Action,
    DeclineEnvit,
    DeclineTruc,
    PlayCard,
    RaiseEnvit,
    RaiseTruc,
)
from truc_engine.betting import envit_value, truc_value
from truc_engine.cards import Card
from truc_engine.deal import new_game, start_hand
from truc_engine.errors import IllegalActionError
from truc_engine.rules import apply_action
from truc_engine.state import (
    ACTIVE_PHASES,
    DEFAULT_TARGET_SCORE,
    NUM_SEATS,
    GameState,
    Phase,
    Seat,
    opponent,
)
from truc_referee.messages import EventKind, GameEvent, PlayerView
from truc_referee.projection import project


class GameFullError(Exception):
    """S'ha demanat seient en una partida que ja té tots els seients ocupats."""


def _pair_text(cards: tuple[Card, ...]) -> str:
    """Les cartes d'una parella d'envit, en una frase: `5 de copes i 6 de bastos`.

    Una sola carta si la parella no lliga: aleshores és l'única que compta.
    """
    return " i ".join(str(card) for card in cards)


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
        if self._state.phase not in ACTIVE_PHASES:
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
        events = self._action_events(before, after, seat, action)

        if after.phase in (Phase.HAND_OVER, Phase.GAME_OVER):
            if after.envit_opener is not None:
                events.append(self._envit_resolved_event(after))
            events.append(self._hand_resolved_event(after))

        if after.phase is Phase.GAME_OVER:
            events.append(self._game_resolved_event(after))

        return events

    def _action_events(
        self,
        before: GameState,
        after: GameState,
        seat: Seat,
        action: Action,
    ) -> list[GameEvent]:
        """Els esdeveniments que expliquen l'acció en si, sense la mà ni la partida."""
        match action:
            case PlayCard():
                return self._play_card_events(before, after, seat, action)
            case RaiseTruc():
                return [self._raise_truc_event(seat, action)]
            case AcceptTruc():
                return [self._accept_truc_event(seat, after)]
            case DeclineTruc():
                return [self._decline_truc_event(seat)]
            case RaiseEnvit():
                return [self._raise_envit_event(seat, action)]
            case AcceptEnvit():
                return [self._accept_envit_event(seat, after)]
            case DeclineEnvit():  # pragma: no branch - `Action` és una unió exhaustiva
                return [self._decline_envit_event(seat)]

    def _play_card_events(
        self,
        before: GameState,
        after: GameState,
        seat: Seat,
        action: PlayCard,
    ) -> list[GameEvent]:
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

        return events

    def _raise_truc_event(self, seat: Seat, action: RaiseTruc) -> GameEvent:
        return GameEvent(
            kind=EventKind.TRUC_RAISED,
            seat=seat,
            truc=action.level,
            message=f"{self.name_of(seat)} {action}.",
        )

    def _accept_truc_event(self, seat: Seat, after: GameState) -> GameEvent:
        value = truc_value(after.truc_level, after.target_score)
        return GameEvent(
            kind=EventKind.TRUC_ACCEPTED,
            seat=seat,
            truc=after.truc_level,
            message=f"{self.name_of(seat)} veu. El truc va a {value} punts.",
        )

    def _decline_truc_event(self, seat: Seat) -> GameEvent:
        return GameEvent(
            kind=EventKind.TRUC_DECLINED,
            seat=seat,
            message=f"{self.name_of(seat)} no veu el truc.",
        )

    def _raise_envit_event(self, seat: Seat, action: RaiseEnvit) -> GameEvent:
        return GameEvent(
            kind=EventKind.ENVIT_RAISED,
            seat=seat,
            envit=action.level,
            message=f"{self.name_of(seat)} {action}.",
        )

    def _accept_envit_event(self, seat: Seat, after: GameState) -> GameEvent:
        value = envit_value(after.envit_level, after.target_score, after.scores)
        return GameEvent(
            kind=EventKind.ENVIT_ACCEPTED,
            seat=seat,
            envit=after.envit_level,
            message=f"{self.name_of(seat)} veu. L'envit va a {value} punts.",
        )

    def _decline_envit_event(self, seat: Seat) -> GameEvent:
        return GameEvent(
            kind=EventKind.ENVIT_DECLINED,
            seat=seat,
            message=f"{self.name_of(seat)} no veu l'envit.",
        )

    def _envit_resolved_event(self, after: GameState) -> GameEvent:
        winner = after.envit_winner
        points = after.envit_points
        assert winner is not None  # pragma: no cover - invariant
        assert points is not None  # pragma: no cover - invariant
        unit = "punt" if points == 1 else "punts"
        showdown = after.envit_showdown

        if showdown is None:
            message = f"{self.name_of(winner)} s'emporta {points} {unit} d'envit: no s'han vist."
        else:
            opener_cards = _pair_text(showdown.opener_pair)
            message = (
                f"{self.name_of(showdown.opener)} ensenya {opener_cards} "
                f"({showdown.opener_value} d'envit)."
            )
            if showdown.responder_pair is not None and showdown.responder_value is not None:
                responder = opponent(showdown.opener)
                responder_cards = _pair_text(showdown.responder_pair)
                message += (
                    f" {self.name_of(responder)} el supera amb {responder_cards} "
                    f"({showdown.responder_value})."
                )
            message += f" {self.name_of(winner)} s'emporta {points} {unit}."

        return GameEvent(
            kind=EventKind.ENVIT_RESOLVED,
            winner=winner,
            points=points,
            showdown=showdown,
            message=message,
        )

    def _hand_resolved_event(self, after: GameState) -> GameEvent:
        winner = after.truc_winner
        points = after.truc_points
        assert winner is not None  # pragma: no cover - invariant
        assert points is not None  # pragma: no cover - invariant
        if points == 0:
            message = (
                f"{self.name_of(winner)} guanya el truc, però la partida ja s'havia "
                "decidit als envits."
            )
        else:
            message = (
                f"{self.name_of(winner)} guanya el truc i suma {points} "
                f"{'punt' if points == 1 else 'punts'} ({after.scores[0]}-{after.scores[1]})."
            )
        return GameEvent(
            kind=EventKind.HAND_RESOLVED,
            winner=winner,
            points=points,
            message=message,
        )

    def _game_resolved_event(self, after: GameState) -> GameEvent:
        winner = after.game_winner
        assert winner is not None  # pragma: no cover - invariant de GAME_OVER
        return GameEvent(
            kind=EventKind.GAME_RESOLVED,
            winner=winner,
            message=(
                f"{self.name_of(winner)} guanya la partida {after.scores[0]}-{after.scores[1]}."
            ),
        )

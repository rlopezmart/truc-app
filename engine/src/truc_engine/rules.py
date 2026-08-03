"""Les dues funcions que mouen la partida.

`legal_actions()` diu què es pot fer, `apply_action()` ho fa. Tota la resta del
projecte passa per aquí: el `referee` no decideix mai res pel seu compte
(invariant 3 de `CLAUDE.md`).

`apply_action()` és **determinista** i **no muta** l'estat que rep: retorna un
estat nou (invariants 1 i 5). Repartir, que és l'única cosa aleatòria, viu a
`deal.py` i el crida qui té el generador.
"""

from truc_engine.actions import Action, PlayCard
from truc_engine.errors import IllegalActionError
from truc_engine.scoring import hand_winner, trick_results
from truc_engine.state import (
    NUM_SEATS,
    GameState,
    Phase,
    PlayedCard,
    Seat,
    Trick,
    opponent,
)
from truc_engine.tricks import resolve_trick


def legal_actions(state: GameState) -> tuple[Action, ...]:
    """Les accions que el jugador de torn pot fer en aquest estat.

    Es pot jugar qualsevol carta de la mà: no hi ha obligació de seguir el pal
    ni de superar la carta de damunt la taula. Si la mà o la partida s'han
    acabat no hi ha cap acció legal, i qui porta la partida ha de cridar
    `deal.start_hand()`.
    """
    if state.phase is not Phase.PLAYING:
        return ()
    return tuple(PlayCard(card=card) for card in state.holdings[state.to_act])


def apply_action(state: GameState, action: Action) -> GameState:
    """Aplica una acció i retorna l'estat resultant.

    Llança `IllegalActionError` si l'acció no és a `legal_actions(state)`.
    L'estat rebut no es modifica mai.
    """
    if action not in legal_actions(state):
        msg = f"Acció il·legal en aquest estat: {action}."
        raise IllegalActionError(msg)

    state = _play_card(state, action)
    if len(state.current_trick) < NUM_SEATS:
        return state.model_copy(update={"to_act": opponent(state.to_act)})
    return _close_trick(state)


def _play_card(state: GameState, action: PlayCard) -> GameState:
    """Treu la carta de la mà del jugador i la posa damunt la taula."""
    seat = state.to_act
    remaining = tuple(card for card in state.holdings[seat] if card != action.card)
    holdings = (remaining, state.holdings[1]) if seat == 0 else (state.holdings[0], remaining)
    return state.model_copy(
        update={
            "holdings": holdings,
            "current_trick": (
                *state.current_trick,
                PlayedCard(seat=seat, card=action.card),
            ),
        }
    )


def _close_trick(state: GameState) -> GameState:
    """Resol la bassa que s'acaba de completar i decideix com continua la mà."""
    winner = resolve_trick(state.current_trick)
    tricks = (*state.tricks, Trick(played=state.current_trick, winner=winner))

    # Un empat no fa canviar mai qui comença.
    leader = state.leader if winner is None else winner

    decided = hand_winner(trick_results(tricks), state.hand_leader)
    if decided is None:
        return state.model_copy(
            update={
                "tricks": tricks,
                "current_trick": (),
                "leader": leader,
                "to_act": leader,
            }
        )
    return _close_hand(state, tricks, leader, decided)


def _close_hand(
    state: GameState,
    tricks: tuple[Trick, ...],
    leader: Seat,
    winner: Seat,
) -> GameState:
    """Suma el punt de la mà i mira si això acaba la partida.

    Provisional mentre no hi hagi apostes: qui guanya la mà suma 1 punt.
    """
    scores = tuple(
        points + 1 if seat == winner else points for seat, points in enumerate(state.scores)
    )
    game_over = scores[winner] >= state.target_score
    return state.model_copy(
        update={
            "tricks": tricks,
            "current_trick": (),
            "leader": leader,
            "scores": scores,
            "hand_winner": winner,
            "phase": Phase.GAME_OVER if game_over else Phase.HAND_OVER,
            "game_winner": winner if game_over else None,
        }
    )

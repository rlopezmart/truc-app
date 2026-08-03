"""Les dues funcions que mouen la partida.

`legal_actions()` diu què es pot fer, `apply_action()` ho fa. Tota la resta del
projecte passa per aquí: el `referee` no decideix mai res pel seu compte
(invariant 3 de `CLAUDE.md`).

`apply_action()` és **determinista** i **no muta** l'estat que rep: retorna un
estat nou (invariants 1 i 5). Repartir, que és l'única cosa aleatòria, viu a
`deal.py` i el crida qui té el generador.
"""

from truc_engine.actions import AcceptTruc, Action, DeclineTruc, PlayCard, RaiseTruc
from truc_engine.betting import next_truc, truc_value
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

    A `Phase.PLAYING` es pot jugar qualsevol carta de la mà —no hi ha obligació
    de seguir el pal ni de superar la carta de damunt la taula— i, si l'escala
    no s'ha exhaurit i qui té el torn no és qui ha pujat l'últim, també pujar
    el truc. A `Phase.TRUC_BETTING` qui ha de respondre pot veure-la, no
    veure-la o pujar-la més. A la resta de fases no hi ha cap acció legal, i
    qui porta la partida ha de cridar `deal.start_hand()`.
    """
    if state.phase is Phase.TRUC_BETTING:
        return _truc_betting_response_actions(state)
    if state.phase is Phase.PLAYING:
        return _playing_actions(state)
    return ()


def _truc_betting_response_actions(state: GameState) -> tuple[Action, ...]:
    if state.pending_truc is None:  # pragma: no cover - invariant de Phase.TRUC_BETTING
        msg = "Estat a Phase.TRUC_BETTING sense cap aposta pendent."
        raise RuntimeError(msg)
    actions: tuple[Action, ...] = (AcceptTruc(), DeclineTruc())
    higher = next_truc(state.pending_truc)
    if higher is not None:
        actions = (*actions, RaiseTruc(level=higher))
    return actions


def _playing_actions(state: GameState) -> tuple[Action, ...]:
    actions: tuple[Action, ...] = tuple(
        PlayCard(card=card) for card in state.holdings[state.to_act]
    )
    if state.last_truc_raiser != state.to_act:
        higher = next_truc(state.truc_level)
        if higher is not None:
            actions = (*actions, RaiseTruc(level=higher))
    return actions


def apply_action(state: GameState, action: Action) -> GameState:
    """Aplica una acció i retorna l'estat resultant.

    Llança `IllegalActionError` si l'acció no és a `legal_actions(state)`.
    L'estat rebut no es modifica mai.
    """
    if action not in legal_actions(state):
        msg = f"Acció il·legal en aquest estat: {action}."
        raise IllegalActionError(msg)

    match action:
        case PlayCard():
            return _play_card_turn(state, action)
        case RaiseTruc():
            return _raise_truc(state, action)
        case AcceptTruc():
            return _accept_truc(state)
        case DeclineTruc():  # pragma: no branch - `Action` és una unió exhaustiva
            return _decline_truc(state)


def _play_card_turn(state: GameState, action: PlayCard) -> GameState:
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


def _raise_truc(state: GameState, action: RaiseTruc) -> GameState:
    """Puja el truc i passa el torn de decisió a l'altre seient.

    Qui obre la ronda és qui té el torn quan encara s'estava jugant; en una
    contrapujada dins la mateixa ronda, l'obridor no canvia.
    """
    opener = state.to_act if state.phase is Phase.PLAYING else state.truc_opener
    return state.model_copy(
        update={
            "phase": Phase.TRUC_BETTING,
            "pending_truc": action.level,
            "truc_opener": opener,
            "last_truc_raiser": state.to_act,
            "to_act": opponent(state.to_act),
        }
    )


def _accept_truc(state: GameState) -> GameState:
    """Veu el truc pendent: puja el valor i el torn torna a qui l'havia obert."""
    if state.pending_truc is None or state.truc_opener is None:  # pragma: no cover - invariant
        msg = "S'ha acceptat una aposta sense cap ronda oberta."
        raise RuntimeError(msg)
    return state.model_copy(
        update={
            "phase": Phase.PLAYING,
            "truc_level": state.pending_truc,
            "pending_truc": None,
            "truc_opener": None,
            "to_act": state.truc_opener,
        }
    )


def _decline_truc(state: GameState) -> GameState:
    """No veu el truc pendent: la mà s'acaba i la guanya qui l'havia cantat.

    Es paguen els punts que valia el truc **abans** de la pujada rebutjada
    (`state.truc_level`), no els del graó que no s'ha acceptat mai. Si algú ja
    havia jugat una carta a la bassa en curs abans de pujar, aquesta carta es
    manté damunt la taula: no desapareix, tot i que la bassa es quedi sense
    resoldre perquè la mà s'acaba aquí.
    """
    winner = opponent(state.to_act)
    return _award_hand(
        state,
        winner,
        tricks=state.tricks,
        leader=state.leader,
        current_trick=state.current_trick,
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
    return _award_hand(state, decided, tricks=tricks, leader=leader)


def _award_hand(
    state: GameState,
    winner: Seat,
    *,
    tricks: tuple[Trick, ...],
    leader: Seat,
    current_trick: tuple[PlayedCard, ...] = (),
) -> GameState:
    """Suma els punts del truc de la mà i mira si això acaba la partida.

    Els punts són els de `state.truc_level`, l'escala del truc: 1 si ningú ha
    apostat, i més si s'ha cantat i acceptat truc, retruc, val nou o val tot.

    `current_trick` per defecte queda buida perquè quan es tanca una bassa
    completa ja s'ha mogut a `tricks`; en un `DeclineTruc` a mig jugar, en
    canvi, `_decline_truc` hi passa la carta que ja hi havia damunt la taula
    perquè no desaparegui.
    """
    points = truc_value(state.truc_level, state.target_score)
    scores = tuple(
        current + points if seat == winner else current for seat, current in enumerate(state.scores)
    )
    game_over = scores[winner] >= state.target_score
    return state.model_copy(
        update={
            "tricks": tricks,
            "current_trick": current_trick,
            "leader": leader,
            "scores": scores,
            "truc_winner": winner,
            "phase": Phase.GAME_OVER if game_over else Phase.HAND_OVER,
            "game_winner": winner if game_over else None,
            "pending_truc": None,
            "truc_opener": None,
        }
    )

"""Les dues funcions que mouen la partida.

`legal_actions()` diu què es pot fer, `apply_action()` ho fa. Tota la resta del
projecte passa per aquí: el `referee` no decideix mai res pel seu compte
(invariant 3 de `CLAUDE.md`).

`apply_action()` és **determinista** i **no muta** l'estat que rep: retorna un
estat nou (invariants 1 i 5). Repartir, que és l'única cosa aleatòria, viu a
`deal.py` i el crida qui té el generador.
"""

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
from truc_engine.betting import (
    TrucLevel,
    declined_envit_level,
    envit_raises,
    envit_value,
    next_truc,
    truc_value,
)
from truc_engine.envit import best_envit, minimal_winning_pair
from truc_engine.errors import IllegalActionError
from truc_engine.scoring import hand_winner, trick_results
from truc_engine.state import (
    NUM_SEATS,
    EnvitShowdown,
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
    de seguir el pal ni de superar la carta de damunt la taula—, pujar el truc
    si l'escala no s'ha exhaurit i qui té el torn no és qui ha pujat l'últim, i
    obrir una ronda d'envits si la finestra encara és oberta (vegeu
    `_envit_window_open()`). A `Phase.TRUC_BETTING` qui ha de respondre pot
    veure el truc, no veure'l, pujar-lo més, o —només en l'excepció de la
    primera proposta— envidar abans de decidir. A `Phase.ENVIT_BETTING` qui ha
    de respondre pot veure l'envit, no veure'l o pujar-lo a qualsevol graó
    superior. A la resta de fases no hi ha cap acció legal, i qui porta la
    partida ha de cridar `deal.start_hand()`.
    """
    if state.phase is Phase.ENVIT_BETTING:
        return _envit_betting_response_actions(state)
    if state.phase is Phase.TRUC_BETTING:
        return _truc_betting_response_actions(state)
    if state.phase is Phase.PLAYING:
        return _playing_actions(state)
    return ()


def _envit_raise_actions(state: GameState) -> tuple[Action, ...]:
    """Els `RaiseEnvit` disponibles per qui té el torn, si la finestra és oberta."""
    if not _envit_window_open(state, state.to_act):
        return ()
    levels = envit_raises(state.envit_level, target_score=state.target_score, scores=state.scores)
    return tuple(RaiseEnvit(level=level) for level in levels)


def _truc_betting_response_actions(state: GameState) -> tuple[Action, ...]:
    if state.pending_truc is None:  # pragma: no cover - invariant de Phase.TRUC_BETTING
        msg = "Estat a Phase.TRUC_BETTING sense cap aposta pendent."
        raise RuntimeError(msg)
    actions: tuple[Action, ...] = (AcceptTruc(), DeclineTruc())
    higher = next_truc(state.pending_truc)
    if higher is not None:
        actions = (*actions, RaiseTruc(level=higher))
    return (*actions, *_envit_raise_actions(state))


def _envit_betting_response_actions(state: GameState) -> tuple[Action, ...]:
    if state.pending_envit is None:  # pragma: no cover - invariant de Phase.ENVIT_BETTING
        msg = "Estat a Phase.ENVIT_BETTING sense cap envit pendent."
        raise RuntimeError(msg)
    actions: tuple[Action, ...] = (AcceptEnvit(), DeclineEnvit())
    levels = envit_raises(state.pending_envit, target_score=state.target_score, scores=state.scores)
    return (*actions, *(RaiseEnvit(level=level) for level in levels))


def _playing_actions(state: GameState) -> tuple[Action, ...]:
    actions: tuple[Action, ...] = tuple(
        PlayCard(card=card) for card in state.holdings[state.to_act]
    )
    if state.last_truc_raiser != state.to_act:
        higher = next_truc(state.truc_level)
        if higher is not None:
            actions = (*actions, RaiseTruc(level=higher))
    return (*actions, *_envit_raise_actions(state))


def _envit_window_open(state: GameState, seat: Seat) -> bool:
    """Si `seat` encara pot encetar (o contrapujar) una ronda d'envits.

    Traducció directa de les regles d'«Apostes en els envits»: en el seu
    primer torn, abans de jugar carta, a la primera bassa, i abans que hi hagi
    hagut cap aposta de truc **acceptada**. L'excepció és la darrera branca:
    qui ha de respondre a la primera proposta de *Truc* de la mà pot envidar
    abans de decidir-se, però només aquesta primera vegada —si el truc ja
    s'ha contrapujat, la finestra torna a ser tancada.
    """
    if state.envit_opener is not None:
        return False  # la ronda ja s'ha jugat: és definitiva
    if state.truc_level is not TrucLevel.NONE:
        return False  # ja hi ha hagut una aposta de truc acceptada
    if state.tricks:
        return False  # ja no som a la primera bassa
    if any(played.seat == seat for played in state.current_trick):
        return False  # ja ha jugat carta
    if state.phase is Phase.TRUC_BETTING:
        return state.pending_truc is TrucLevel.TRUC
    return state.phase is Phase.PLAYING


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
        case DeclineTruc():
            return _decline_truc(state)
        case RaiseEnvit():
            return _raise_envit(state, action)
        case AcceptEnvit():
            return _accept_envit(state)
        case DeclineEnvit():  # pragma: no branch - `Action` és una unió exhaustiva
            return _decline_envit(state)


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
    resoldre perquè la mà s'acaba aquí. Si hi havia una ronda d'envits ja
    resolta en joc, `_close_hand()` la paga igualment, i abans que el truc.
    """
    winner = opponent(state.to_act)
    return _close_hand(
        state,
        winner,
        tricks=state.tricks,
        leader=state.leader,
        current_trick=state.current_trick,
    )


def _raise_envit(state: GameState, action: RaiseEnvit) -> GameState:
    """Puja l'envit i passa el torn de decisió a l'altre seient.

    Com amb el truc, qui obre la ronda és qui la té en el moment d'obrir-la
    —independentment de si la fase era `PLAYING` o `TRUC_BETTING`, per cobrir
    l'excepció d'envidar abans de respondre al primer truc—, i en una
    contrapujada l'obridor no canvia. A diferència del truc, `envit_level` es
    va actualitzant a cada pujada, no només en acceptar: si es rebutja
    aquesta pujada, es paga la que hi havia abans (`declined_envit_level()`
    ho fa servir tal qual), no un graó fictici.
    """
    opener = state.envit_opener if state.envit_opener is not None else state.to_act
    envit_level = state.pending_envit if state.pending_envit is not None else state.envit_level
    return state.model_copy(
        update={
            "phase": Phase.ENVIT_BETTING,
            "envit_level": envit_level,
            "pending_envit": action.level,
            "envit_opener": opener,
            "to_act": opponent(state.to_act),
        }
    )


def _envit_return_phase(state: GameState) -> Phase:
    """La fase a la qual es torna en resoldre una ronda d'envits.

    `Phase.TRUC_BETTING` si l'envit s'ha encetat dins la finestra
    d'excepció —hi ha un truc encara pendent de resposta—, `Phase.PLAYING`
    altrament.
    """
    return Phase.TRUC_BETTING if state.pending_truc is not None else Phase.PLAYING


def _accept_envit(state: GameState) -> GameState:
    """Veu l'envit pendent: puja el valor i el torn torna a qui l'havia obert.

    A diferència del truc, `envit_opener` **no** es buida: un cop jugada, la
    ronda d'envits és definitiva (game-rules.md: «cap jugador torna a tenir
    paraula»), i `envit_opener` és el senyal que ho marca.
    """
    if state.pending_envit is None or state.envit_opener is None:  # pragma: no cover - invariant
        msg = "S'ha acceptat un envit sense cap ronda oberta."
        raise RuntimeError(msg)
    return state.model_copy(
        update={
            "phase": _envit_return_phase(state),
            "envit_level": state.pending_envit,
            "pending_envit": None,
            "to_act": state.envit_opener,
        }
    )


def _decline_envit(state: GameState) -> GameState:
    """No veu l'envit pendent: es marca qui l'ha rebutjat i la mà continua.

    A diferència del truc, rebutjar un envit no acaba la mà: els punts es
    paguen al tancament, per si un truc en joc encara els supera en
    importància (no en valor: els envits sempre es paguen primer).
    """
    if state.pending_envit is None or state.envit_opener is None:  # pragma: no cover - invariant
        msg = "S'ha rebutjat un envit sense cap ronda oberta."
        raise RuntimeError(msg)
    return state.model_copy(
        update={
            "phase": _envit_return_phase(state),
            "envit_level": declined_envit_level(state.envit_level),
            "pending_envit": None,
            "envit_declined_by": state.to_act,
            "to_act": state.envit_opener,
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
    return _close_hand(state, decided, tricks=tricks, leader=leader)


def _settle_envit(state: GameState) -> tuple[Seat | None, int, EnvitShowdown | None]:
    """Resol la ronda d'envits d'aquesta mà, si n'hi ha hagut cap.

    Retorna qui guanya els envits (`None` si no s'hi ha envidat), els punts
    que val, i el `EnvitShowdown` del recompte (`None` si no hi ha hagut
    recompte: no s'ha envidat, o s'ha rebutjat i per tant ningú ensenya res).
    """
    if state.envit_opener is None:
        return None, 0, None

    points = envit_value(state.envit_level, state.target_score, state.scores)

    if state.envit_declined_by is not None:
        return opponent(state.envit_declined_by), points, None

    opener = state.envit_opener
    responder = opponent(opener)
    opener_pair = best_envit(state.dealt[opener])
    allow_tie = responder == state.hand_leader

    try:
        responder_pair = minimal_winning_pair(
            state.dealt[responder], beat=opener_pair.value, allow_tie=allow_tie
        )
    except ValueError:
        showdown = EnvitShowdown(
            opener=opener,
            opener_pair=opener_pair.cards,
            opener_value=opener_pair.value,
            responder_pair=None,
            responder_value=None,
            winner=opener,
        )
        return opener, points, showdown

    showdown = EnvitShowdown(
        opener=opener,
        opener_pair=opener_pair.cards,
        opener_value=opener_pair.value,
        responder_pair=responder_pair.cards,
        responder_value=responder_pair.value,
        winner=responder,
    )
    return responder, points, showdown


def _add_points(scores: tuple[int, int], winner: Seat, points: int) -> tuple[int, int]:
    """Els punts d'un seient, sense tocar els de l'altre."""
    first, second = scores
    return (first + points, second) if winner == 0 else (first, second + points)


def _seat_at_target(scores: tuple[int, int], target_score: int) -> Seat | None:
    """Qui ha arribat a la puntuació objectiu, o `None` si encara ningú."""
    if scores[0] >= target_score:
        return 0
    if scores[1] >= target_score:
        return 1
    return None


def _close_hand(
    state: GameState,
    truc_winner: Seat,
    *,
    tricks: tuple[Trick, ...],
    leader: Seat,
    current_trick: tuple[PlayedCard, ...] = (),
) -> GameState:
    """Tanca la mà: primer resol i paga els envits, després el truc.

    Vegeu «El tancament de la mà» a docs/game-rules.md: els envits tenen
    prioritat. Si els seus punts ja fan guanyar la partida, el truc no arriba
    a pagar-se (`truc_points` queda a 0) i la partida s'acaba aquí mateix.

    `current_trick` per defecte queda buida perquè quan es tanca una bassa
    completa ja s'ha mogut a `tricks`; en un `DeclineTruc` a mig jugar, en
    canvi, hi arriba la carta que ja hi havia damunt la taula perquè no
    desaparegui.
    """
    envit_winner, envit_points, showdown = _settle_envit(state)
    scores = state.scores
    if envit_winner is not None:
        scores = _add_points(scores, envit_winner, envit_points)

    game_winner = _seat_at_target(scores, state.target_score)
    truc_points = 0
    if game_winner is None:
        truc_points = truc_value(state.truc_level, state.target_score)
        scores = _add_points(scores, truc_winner, truc_points)
        game_winner = _seat_at_target(scores, state.target_score)

    return state.model_copy(
        update={
            "tricks": tricks,
            "current_trick": current_trick,
            "leader": leader,
            "scores": scores,
            "truc_winner": truc_winner,
            "truc_points": truc_points,
            "envit_winner": envit_winner,
            "envit_points": envit_points,
            "envit_showdown": showdown,
            "phase": Phase.GAME_OVER if game_winner is not None else Phase.HAND_OVER,
            "game_winner": game_winner,
            "pending_truc": None,
            "truc_opener": None,
            "pending_envit": None,
        }
    )

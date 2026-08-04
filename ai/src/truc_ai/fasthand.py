"""Recorregut ràpid de l'arbre d'una mà, sense Pydantic (ai/agent-approaches.md §3-A).

`engine.rules.apply_action()` és pur i correcte, però cada crida fa un
`GameState.model_copy()` (~50 µs): massa car per als milions de recorreguts
que demana una cerca de veritat (fictitious play, millor resposta). Aquest
mòdul en fa una traducció **línia a línia** a Python pla —cartes com a
enters, estat amb `__slots__` (via `@dataclass(slots=True)`), cap validació
de Pydantic. Reutilitza directament les funcions pures d'`engine` que ja no
depenen de `GameState` (`next_truc`, `truc_value`, `envit_raises`,
`envit_value`, `declined_envit_level`, `hand_winner`, `Phase`): la seva
lògica no es duplica, només la del contenidor d'estat.

**Àmbit: una sola mà**, no una partida sencera. El marcador i la puntuació
objectiu hi entren com a paràmetres —calen per calcular `la falta`/`val
tot` i per saber si els envits ja decideixen la partida abans que el truc
arribi a pagar-se— però `fasthand` no reparteix mans noves ni decideix qui
guanya la partida: això és feina de qui el crida.

`apply_action()` és pur i en retorna un `HandState` **nou**, com `engine`: no
hi ha `undo()`. És més senzill i molt menys arriscat que mutar in situ, i ja
estalvia la major part del cost real —la validació de Pydantic, no la còpia
en si. A diferència d'`engine.apply_action()`, **no comprova legalitat**: es
confia que l'acció ve de `legal_actions()`, perquè és precisament aquesta
comprovació la que es vol estalviar en un recorregut de milions de nodes.

**Conformitat obligatòria:** `ai/tests/test_fasthand_conformance.py` recorre
arbres en paral·lel amb `engine` i comprova que coincideixen a cada node
(invariant 1 de `CLAUDE.md`: `engine` continua sent la font de veritat).
"""

from dataclasses import dataclass, fields
from operator import attrgetter
from typing import Final

from truc_engine.betting import (
    EnvitLevel,
    TrucLevel,
    declined_envit_level,
    envit_raises,
    envit_value,
    next_truc,
    truc_value,
)
from truc_engine.cards import DECK, Card
from truc_engine.envit import ENVIT_VALUE, MATCHES_ALL
from truc_engine.hierarchy import strength as _card_strength
from truc_engine.scoring import hand_winner
from truc_engine.state import NUM_SEATS, Phase, Seat

CardInt = int
"""Una carta com el seu índex a `DECK` (0-35), no un `Card`."""

CardTriple = tuple[CardInt, CardInt, CardInt]

Action = tuple[object, ...]
"""Una acció com a tupla amb un tag al davant: `("play", carta)`,
`("raise_truc", nivell)`, `("accept_truc",)`, `("decline_truc",)`,
`("raise_envit", nivell)`, `("accept_envit",)`, `("decline_envit",)`.

Tipada fluixa a posta (`tuple[object, ...]`, no una unió discriminada): és
una acció interna d'alt rendiment, no un missatge de protocol;
`apply_action()` ja documenta que no en comprova la legalitat."""

_NUM_CARDS: Final[int] = len(DECK)

STRENGTH: Final[tuple[int, ...]] = tuple(_card_strength(card) for card in DECK)
"""Força (1-15) de cada carta, indexada pel seu enter. Menys és més fort."""

_ENVIT_VALUE_BY_INT: Final[tuple[int, ...]] = tuple(ENVIT_VALUE[card] for card in DECK)

_MATCHES_ALL_INTS: Final[frozenset[int]] = frozenset(
    index for index, card in enumerate(DECK) if card in MATCHES_ALL
)


def card_index(card: Card) -> int:
    """L'índex de `card` a `DECK`, per traduir cap a `fasthand`."""
    return DECK.index(card)


def card_at(index: CardInt) -> Card:
    """La carta a `index`, per traduir de `fasthand` cap enrere."""
    return DECK[index]


def _lliga_ints(a: CardInt, b: CardInt) -> bool:
    return DECK[a].suit == DECK[b].suit or a in _MATCHES_ALL_INTS or b in _MATCHES_ALL_INTS


def _pair_value(a: CardInt, b: CardInt) -> int:
    if _lliga_ints(a, b):
        return 20 + _ENVIT_VALUE_BY_INT[a] + _ENVIT_VALUE_BY_INT[b]
    return max(_ENVIT_VALUE_BY_INT[a], _ENVIT_VALUE_BY_INT[b])


_PAIR_VALUE: Final[tuple[tuple[int, ...], ...]] = tuple(
    tuple(_pair_value(a, b) if a != b else -1 for b in range(_NUM_CARDS)) for a in range(_NUM_CARDS)
)
"""`_PAIR_VALUE[a][b]` -> valor d'envit de la parella `(a, b)`. `-1` a la
diagonal (una carta no es combina amb ella mateixa): no s'hi accedeix mai."""


def best_envit_value(cards: CardTriple) -> int:
    """El valor d'envit màxim entre les tres parelles possibles de `cards`.

    Equivalent a `truc_engine.envit.best_envit(cards).value`, però sobre
    enters i sense construir cap `EnvitPair`."""
    a, b, c = cards
    return max(_PAIR_VALUE[a][b], _PAIR_VALUE[a][c], _PAIR_VALUE[b][c])


@dataclass(slots=True)
class HandState:
    """Estat d'una mà en curs. Vegeu el mòdul: `apply_action()` en retorna
    sempre un de nou, mai el muta."""

    target_score: int
    scores: tuple[int, int]
    """Marcador **abans** d'aquesta mà. No el modifica: només el consulta."""

    hand_leader: Seat
    leader: Seat
    to_act: Seat

    holdings: tuple[tuple[CardInt, ...], tuple[CardInt, ...]]
    dealt: tuple[CardTriple, CardTriple]

    current_trick: tuple[tuple[Seat, CardInt], ...]
    trick_results: tuple[Seat | None, ...]

    phase: Phase

    truc_level: TrucLevel = TrucLevel.NONE
    pending_truc: TrucLevel | None = None
    truc_opener: Seat | None = None
    last_truc_raiser: Seat | None = None

    envit_level: EnvitLevel = EnvitLevel.NONE
    pending_envit: EnvitLevel | None = None
    envit_opener: Seat | None = None
    envit_declined_by: Seat | None = None

    # Només tenen valor un cop `phase` és `Phase.HAND_OVER`.
    truc_winner: Seat | None = None
    truc_points: int | None = None
    envit_winner: Seat | None = None
    envit_points: int | None = None
    game_winner: Seat | None = None


_FIELDS: Final[tuple[str, ...]] = tuple(f.name for f in fields(HandState))
"""Noms dels camps de `HandState`, en l'ordre del constructor."""

_FIELD_INDEX: Final[dict[str, int]] = {name: index for index, name in enumerate(_FIELDS)}

_GETTER: Final = attrgetter(*_FIELDS)
"""Llegeix tots els camps de `HandState` d'un cop. Molt més ràpid que un bucle
de `getattr()` propi, i muntar-lo un sol cop estalvia tornar a inspeccionar
`HandState` a cada crida de `_clone()`."""


def _clone(state: HandState, **changes: object) -> HandState:
    """Un `HandState` nou igual que `state`, amb `changes` aplicats.

    Igual que `dataclasses.replace()`, però sense passar per la seva
    maquinària genèrica de reflexió: en un recorregut de milions de nodes,
    aquesta diferència compta (vegeu el mòdul)."""
    values = list(_GETTER(state))
    for name, value in changes.items():
        values[_FIELD_INDEX[name]] = value
    return HandState(*values)


def new_hand(
    *,
    target_score: int,
    scores: tuple[int, int],
    hand_leader: Seat,
    holdings: tuple[CardTriple, CardTriple],
) -> HandState:
    """Comença una mà nova. `holdings` són les cartes repartides als dos seients."""
    return HandState(
        target_score=target_score,
        scores=scores,
        hand_leader=hand_leader,
        leader=hand_leader,
        to_act=hand_leader,
        holdings=holdings,
        dealt=holdings,
        current_trick=(),
        trick_results=(),
        phase=Phase.PLAYING,
    )


def is_terminal(state: HandState) -> bool:
    """Si la mà ja s'ha tancat i els punts ja estan decidits."""
    return state.phase is Phase.HAND_OVER


def _envit_window_open(state: HandState, seat: Seat) -> bool:
    """Traducció directa de `engine.rules._envit_window_open()`."""
    if state.envit_opener is not None:
        return False
    if state.truc_level is not TrucLevel.NONE:
        return False
    if state.trick_results:
        return False
    if any(played_seat == seat for played_seat, _ in state.current_trick):
        return False
    if state.phase is Phase.TRUC_BETTING:
        return state.pending_truc is TrucLevel.TRUC
    return state.phase is Phase.PLAYING


def _envit_raise_actions(state: HandState) -> tuple[Action, ...]:
    if not _envit_window_open(state, state.to_act):
        return ()
    levels = envit_raises(state.envit_level, target_score=state.target_score, scores=state.scores)
    return tuple(("raise_envit", level) for level in levels)


def _truc_betting_response_actions(state: HandState) -> tuple[Action, ...]:
    actions: tuple[Action, ...] = (("accept_truc",), ("decline_truc",))
    assert state.pending_truc is not None  # pragma: no cover - invariant de TRUC_BETTING
    higher = next_truc(state.pending_truc)
    if higher is not None:
        actions = (*actions, ("raise_truc", higher))
    return (*actions, *_envit_raise_actions(state))


def _envit_betting_response_actions(state: HandState) -> tuple[Action, ...]:
    actions: tuple[Action, ...] = (("accept_envit",), ("decline_envit",))
    assert state.pending_envit is not None  # pragma: no cover - invariant d'ENVIT_BETTING
    levels = envit_raises(state.pending_envit, target_score=state.target_score, scores=state.scores)
    return (*actions, *(("raise_envit", level) for level in levels))


def _playing_actions(state: HandState) -> tuple[Action, ...]:
    actions: tuple[Action, ...] = tuple(("play", card) for card in state.holdings[state.to_act])
    if state.last_truc_raiser != state.to_act:
        higher = next_truc(state.truc_level)
        if higher is not None:
            actions = (*actions, ("raise_truc", higher))
    return (*actions, *_envit_raise_actions(state))


def legal_actions(state: HandState) -> tuple[Action, ...]:
    """Traducció directa d'`engine.rules.legal_actions()`."""
    if state.phase is Phase.ENVIT_BETTING:
        return _envit_betting_response_actions(state)
    if state.phase is Phase.TRUC_BETTING:
        return _truc_betting_response_actions(state)
    if state.phase is Phase.PLAYING:
        return _playing_actions(state)
    return ()


def _play_card(state: HandState, card: CardInt) -> HandState:
    seat = state.to_act
    remaining = tuple(c for c in state.holdings[seat] if c != card)
    holdings = (remaining, state.holdings[1]) if seat == 0 else (state.holdings[0], remaining)
    return _clone(
        state,
        holdings=holdings,
        current_trick=(*state.current_trick, (seat, card)),
    )


def _play_card_turn(state: HandState, card: CardInt) -> HandState:
    state = _play_card(state, card)
    if len(state.current_trick) < NUM_SEATS:
        return _clone(state, to_act=1 - state.to_act)
    return _close_trick(state)


def _raise_truc(state: HandState, level: TrucLevel) -> HandState:
    opener = state.to_act if state.phase is Phase.PLAYING else state.truc_opener
    return _clone(
        state,
        phase=Phase.TRUC_BETTING,
        pending_truc=level,
        truc_opener=opener,
        last_truc_raiser=state.to_act,
        to_act=1 - state.to_act,
    )


def _accept_truc(state: HandState) -> HandState:
    assert state.pending_truc is not None  # pragma: no cover - invariant
    assert state.truc_opener is not None  # pragma: no cover - invariant
    return _clone(
        state,
        phase=Phase.PLAYING,
        truc_level=state.pending_truc,
        pending_truc=None,
        to_act=state.truc_opener,
        truc_opener=None,
    )


def _decline_truc(state: HandState) -> HandState:
    winner = 1 - state.to_act
    return _close_hand(state, winner, current_trick=state.current_trick)


def _raise_envit(state: HandState, level: EnvitLevel) -> HandState:
    opener = state.envit_opener if state.envit_opener is not None else state.to_act
    envit_level = state.pending_envit if state.pending_envit is not None else state.envit_level
    return _clone(
        state,
        phase=Phase.ENVIT_BETTING,
        envit_level=envit_level,
        pending_envit=level,
        envit_opener=opener,
        to_act=1 - state.to_act,
    )


def _envit_return_phase(state: HandState) -> Phase:
    return Phase.TRUC_BETTING if state.pending_truc is not None else Phase.PLAYING


def _accept_envit(state: HandState) -> HandState:
    assert state.pending_envit is not None  # pragma: no cover - invariant
    assert state.envit_opener is not None  # pragma: no cover - invariant
    return _clone(
        state,
        phase=_envit_return_phase(state),
        envit_level=state.pending_envit,
        pending_envit=None,
        to_act=state.envit_opener,
    )


def _decline_envit(state: HandState) -> HandState:
    assert state.pending_envit is not None  # pragma: no cover - invariant
    assert state.envit_opener is not None  # pragma: no cover - invariant
    return _clone(
        state,
        phase=_envit_return_phase(state),
        envit_level=declined_envit_level(state.envit_level),
        pending_envit=None,
        envit_declined_by=state.to_act,
        to_act=state.envit_opener,
    )


def _resolve_trick(trick: tuple[tuple[Seat, CardInt], ...]) -> Seat | None:
    (seat_a, card_a), (seat_b, card_b) = trick
    strength_a, strength_b = STRENGTH[card_a], STRENGTH[card_b]
    if strength_a < strength_b:
        return seat_a
    if strength_b < strength_a:
        return seat_b
    return None


def _close_trick(state: HandState) -> HandState:
    winner = _resolve_trick(state.current_trick)
    trick_results = (*state.trick_results, winner)
    leader = state.leader if winner is None else winner

    decided = hand_winner(trick_results, state.hand_leader)
    if decided is None:
        return _clone(
            state,
            trick_results=trick_results,
            current_trick=(),
            leader=leader,
            to_act=leader,
        )
    return _close_hand(state, decided, trick_results=trick_results, leader=leader)


def _settle_envit(state: HandState) -> tuple[Seat | None, int]:
    """Qui guanya els envits d'aquesta mà (`None` si no s'hi ha envidat) i els punts."""
    if state.envit_opener is None:
        return None, 0

    points = envit_value(state.envit_level, state.target_score, state.scores)
    if state.envit_declined_by is not None:
        return 1 - state.envit_declined_by, points

    opener = state.envit_opener
    responder = 1 - opener
    opener_value = best_envit_value(state.dealt[opener])
    responder_value = best_envit_value(state.dealt[responder])
    allow_tie = responder == state.hand_leader
    qualifies = responder_value > opener_value or (allow_tie and responder_value == opener_value)
    return (responder if qualifies else opener), points


def _add_points(scores: tuple[int, int], winner: Seat, points: int) -> tuple[int, int]:
    first, second = scores
    return (first + points, second) if winner == 0 else (first, second + points)


def _seat_at_target(scores: tuple[int, int], target_score: int) -> Seat | None:
    if scores[0] >= target_score:
        return 0
    if scores[1] >= target_score:
        return 1
    return None


def _close_hand(
    state: HandState,
    truc_winner: Seat,
    *,
    trick_results: tuple[Seat | None, ...] | None = None,
    leader: Seat | None = None,
    current_trick: tuple[tuple[Seat, CardInt], ...] = (),
) -> HandState:
    trick_results = state.trick_results if trick_results is None else trick_results
    leader = state.leader if leader is None else leader

    envit_winner, envit_points = _settle_envit(state)
    scores = state.scores
    if envit_winner is not None:
        scores = _add_points(scores, envit_winner, envit_points)

    game_winner = _seat_at_target(scores, state.target_score)
    truc_points = 0
    if game_winner is None:
        truc_points = truc_value(state.truc_level, state.target_score)
        scores = _add_points(scores, truc_winner, truc_points)
        game_winner = _seat_at_target(scores, state.target_score)

    return _clone(
        state,
        phase=Phase.HAND_OVER,
        trick_results=trick_results,
        current_trick=current_trick,
        leader=leader,
        truc_winner=truc_winner,
        truc_points=truc_points,
        envit_winner=envit_winner,
        envit_points=envit_points,
        game_winner=game_winner,
        pending_truc=None,
        truc_opener=None,
        pending_envit=None,
    )


def apply_action(state: HandState, action: Action) -> HandState:
    """Aplica `action` i retorna l'estat resultant. **No comprova legalitat**:
    `action` ha de venir de `legal_actions(state)`."""
    kind = action[0]
    if kind == "play":
        return _play_card_turn(state, action[1])  # type: ignore[arg-type]
    if kind == "raise_truc":
        return _raise_truc(state, action[1])  # type: ignore[arg-type]
    if kind == "accept_truc":
        return _accept_truc(state)
    if kind == "decline_truc":
        return _decline_truc(state)
    if kind == "raise_envit":
        return _raise_envit(state, action[1])  # type: ignore[arg-type]
    if kind == "accept_envit":
        return _accept_envit(state)
    if kind == "decline_envit":
        return _decline_envit(state)
    msg = f"Acció desconeguda: {action!r}."  # pragma: no cover - invariant
    raise ValueError(msg)

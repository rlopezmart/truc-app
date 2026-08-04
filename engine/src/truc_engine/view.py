"""La censura de l'estat vista des d'un seient.

Què és públic i què no **és una regla del joc**, no una decisió de transport
(decisió 013 de docs/decisions.md): per això viu aquí, no a `referee`. Del
contrari només se'n diu **quantes** cartes li queden. Les basses ja resoltes i
les cartes de la bassa en curs són públiques: ja s'han vist damunt la taula.
El nivell de les apostes també és públic: s'han cantat en veu alta.
`your_envit` es calcula sobre `state.dealt[seat]`, mai sobre les cartes
repartides a l'oponent.

`referee/projection.py` hi afegeix `type` i `game_id` per construir el
`PlayerView` que de debò viatja pel protocol; és l'únic lloc que ho fa
(invariant 4 de `CLAUDE.md`). `SeatView` és, estructuralment, el mateix
`Protocol AgentView` que demana `ai` (decisió 008): qualsevol camp que
s'hi afegeixi ha d'anar als dos llocs.
"""

from pydantic import BaseModel, ConfigDict

from truc_engine.actions import Action
from truc_engine.betting import EnvitLevel, TrucLevel, envit_value, truc_value
from truc_engine.cards import Card
from truc_engine.envit import EnvitPair, best_envit
from truc_engine.rules import legal_actions
from truc_engine.state import (
    ACTIVE_PHASES,
    EnvitShowdown,
    GameState,
    Phase,
    PlayedCard,
    Seat,
    Trick,
    opponent,
)


class SeatView(BaseModel):
    """La vista censurada d'un seient sobre `GameState`. Immutable.

    Els mateixos camps que `truc_referee.messages.PlayerView`, menys `type` i
    `game_id`: aquells són transport, no censura (decisió 013).
    """

    model_config = ConfigDict(frozen=True)

    seat: Seat
    holding: tuple[Card, ...]
    """Les cartes de qui rep aquesta vista. Les seves i prou."""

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
    """Buida si no és el torn de qui rep aquesta vista."""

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


def project_seat(state: GameState, seat: Seat) -> SeatView:
    """La vista de `seat` sobre `state`."""
    your_turn = state.phase in ACTIVE_PHASES and state.to_act == seat
    return SeatView(
        seat=seat,
        holding=state.holdings[seat],
        opponent_card_count=len(state.holdings[opponent(seat)]),
        current_trick=state.current_trick,
        tricks=state.tricks,
        scores=state.scores,
        target_score=state.target_score,
        hand_number=state.hand_number,
        hand_leader=state.hand_leader,
        leader=state.leader,
        to_act=state.to_act,
        phase=state.phase,
        truc_level=state.truc_level,
        pending_truc=state.pending_truc,
        truc_value=truc_value(state.truc_level, state.target_score),
        pending_truc_value=(
            truc_value(state.pending_truc, state.target_score)
            if state.pending_truc is not None
            else None
        ),
        envit_level=state.envit_level,
        pending_envit=state.pending_envit,
        envit_value=envit_value(state.envit_level, state.target_score, state.scores),
        pending_envit_value=(
            envit_value(state.pending_envit, state.target_score, state.scores)
            if state.pending_envit is not None
            else None
        ),
        envit_opener=state.envit_opener,
        envit_declined_by=state.envit_declined_by,
        last_truc_raiser=state.last_truc_raiser,
        your_envit=best_envit(state.dealt[seat]),
        your_turn=your_turn,
        legal_actions=legal_actions(state) if your_turn else (),
        truc_winner=state.truc_winner,
        truc_points=state.truc_points,
        envit_winner=state.envit_winner,
        envit_points=state.envit_points,
        envit_showdown=state.envit_showdown,
        game_winner=state.game_winner,
    )

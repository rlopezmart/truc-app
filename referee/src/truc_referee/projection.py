"""La censura de l'estat abans d'enviar-lo a un client.

**Aquest és l'únic lloc del projecte on es construeix un `PlayerView`**
(invariant 4 de `CLAUDE.md` i invariant de docs/ws-protocol.md). El servidor
projecta; el client no filtra res. Si mai cal que un client vegi alguna cosa
nova, es canvia aquí i enlloc més.

La censura és una frontera de seguretat, no una decisió de presentació: un
agent d'IA rep exactament aquesta mateixa projecció que un humà.
"""

from truc_engine.betting import envit_value, truc_value
from truc_engine.envit import best_envit
from truc_engine.rules import legal_actions
from truc_engine.state import ACTIVE_PHASES, GameState, Seat, opponent
from truc_referee.messages import PlayerView


def project(state: GameState, seat: Seat, *, game_id: str) -> PlayerView:
    """La vista de `seat` sobre `state`.

    Del contrari només se'n diu **quantes** cartes li queden. Les basses ja
    resoltes i les cartes de la bassa en curs són públiques: ja s'han vist
    damunt la taula. El nivell de les apostes també és públic: s'han cantat en
    veu alta. `your_envit` es calcula sobre `state.dealt[seat]`, mai sobre les
    cartes repartides a l'oponent.
    """
    your_turn = state.phase in ACTIVE_PHASES and state.to_act == seat
    return PlayerView(
        game_id=game_id,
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

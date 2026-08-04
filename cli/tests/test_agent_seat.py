"""La prova que manté l'agent al dia amb el protocol.

Si `PlayerView` deixa de tenir algun camp que `AgentView` demana, `mypy
--strict` peta aquí abans que enlloc més: és la manera de saber que
`RandomAgent` continua sent vàlid sense haver-lo de tocar quan canviï la
projecció.
"""

from random import Random

from truc_ai import AgentView, RandomAgent
from truc_engine.actions import PlayCard
from truc_engine.betting import EnvitLevel, TrucLevel
from truc_engine.cards import Card, Rank, Suit
from truc_engine.envit import best_envit
from truc_engine.state import Phase
from truc_referee.messages import PlayerView


def _view() -> PlayerView:
    card = Card(rank=Rank.ONZE, suit=Suit.BASTOS)
    dealt = (card, Card(rank=Rank.TRES, suit=Suit.COPES), Card(rank=Rank.CINC, suit=Suit.OROS))
    return PlayerView(
        game_id="taula",
        seat=0,
        holding=(card,),
        opponent_card_count=3,
        current_trick=(),
        tricks=(),
        scores=(0, 0),
        target_score=24,
        hand_number=1,
        hand_leader=0,
        leader=0,
        to_act=0,
        phase=Phase.PLAYING,
        truc_level=TrucLevel.NONE,
        pending_truc=None,
        truc_value=1,
        pending_truc_value=None,
        envit_level=EnvitLevel.NONE,
        pending_envit=None,
        envit_value=0,
        pending_envit_value=None,
        envit_opener=None,
        envit_declined_by=None,
        last_truc_raiser=None,
        your_envit=best_envit(dealt),
        your_turn=True,
        legal_actions=(PlayCard(card=card),),
        truc_winner=None,
        truc_points=None,
        envit_winner=None,
        envit_points=None,
        envit_showdown=None,
        game_winner=None,
    )


def test_a_player_view_satisfies_the_agent_view_protocol() -> None:
    view: AgentView = _view()
    action = RandomAgent(Random(0)).choose_action(view)
    assert action in view.legal_actions
